/**********************************************************************************/
/* MIT License                                                                    */
/*                                                                                */
/* Copyright (c) 2020, 2021 JetBrains-Research                                    */
/*                                                                                */
/* Permission is hereby granted, free of charge, to any person obtaining a copy   */
/* of this software and associated documentation files (the "Software"), to deal  */
/* in the Software without restriction, including without limitation the rights   */
/* to use, copy, modify, merge, publish, distribute, sublicense, and/or sell      */
/* copies of the Software, and to permit persons to whom the Software is          */
/* furnished to do so, subject to the following conditions:                       */
/*                                                                                */
/* The above copyright notice and this permission notice shall be included in all */
/* copies or substantial portions of the Software.                                */
/*                                                                                */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR     */
/* IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,       */
/* FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE    */
/* AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER         */
/* LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,  */
/* OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE  */
/* SOFTWARE.                                                                      */
/**********************************************************************************/

#include <cassert>
#include <core/error.hpp>
#include <cstring>
#include <cuda/cuda_instance.hpp>
#include <cub/device/device_scan.cuh>
#include <limits>
#include <string>

namespace cubool {

    volatile CudaInstance* CudaInstance::gInstance = nullptr;

    CudaInstance::CudaInstance(bool useManagedMemory) {
        gInstance   = this;
        mMemoryType = useManagedMemory ? Managed : Default;
    }

    CudaInstance::~CudaInstance() {
        assert(mHostAllocCount == 0);
        assert(mDeviceAllocCount == 0);

        if (mSpgemmWorkspace != nullptr)
            cudaFree(mSpgemmWorkspace);
        if (mScanWorkspace != nullptr)
            cudaFree(mScanWorkspace);
        gInstance = nullptr;
    }

    bool CudaInstance::tryScanRowOffsets(index* counts, size_t count) {
#ifdef CUDA_API_PER_THREAD_DEFAULT_STREAM
        return false;
#else
        constexpr size_t capacity = 8192;
        if (mMemoryType != Default || !count || count > std::numeric_limits<int>::max())
            return false;

        // The SpGEMM workspace can still hold the permutation of this product
        // and prepared rows of later products in the same batch.
        std::unique_lock<std::mutex> guard(mScanMutex, std::try_to_lock);
        if (!guard.owns_lock())
            return false;
        int device = -1;
        if (cudaGetDevice(&device) != cudaSuccess || (mScanWorkspace && mScanDevice != device))
            return false;
        const auto scan = [&](void* scratch, size_t& bytes) {
            const auto status = cub::DeviceScan::ExclusiveSum(
                scratch, bytes, counts, counts, static_cast<int>(count));
            if (status != cudaSuccess)
                RAISE_ERROR(DeviceError, cudaGetErrorString(status));
        };
        size_t bytes = 0;
        scan(nullptr, bytes);
        if (bytes > capacity)
            return false;
        if (!mScanWorkspace) {
            void* ptr = nullptr;
            const auto status = cudaMalloc(&ptr, capacity);
            if (status == cudaErrorMemoryAllocation) {
                cudaGetLastError();
                return false;
            }
            if (status != cudaSuccess)
                RAISE_ERROR(MemOpFailed, cudaGetErrorString(status));
            mScanWorkspace = ptr;
            mScanDevice = device;
        }
        // A later scan on the same legacy stream cannot overtake this one.
        // Consumers either read the last offset or enqueue work on this stream.
        scan(mScanWorkspace, bytes);
        return true;
#endif
    }

    CudaInstance::SpgemmWorkspace CudaInstance::acquireSpgemmWorkspace(size_t bytes) {
        constexpr size_t limit = 1u << 20;
        if (mMemoryType != Default || bytes > limit)
            return {};

        SpgemmWorkspace workspace{std::unique_lock<std::mutex>(mSpgemmMutex, std::try_to_lock)};
        if (!workspace.lock.owns_lock())
            return {};

        int device = -1;
        if (cudaGetDevice(&device) != cudaSuccess ||
            (mSpgemmWorkspace != nullptr && mSpgemmDevice != device))
            return {};

        if (bytes > mSpgemmCapacity) {
            if (mSpgemmWorkspace != nullptr) {
                if (cudaFree(mSpgemmWorkspace) != cudaSuccess)
                    RAISE_ERROR(MemOpFailed, "Failed to release the SpGEMM workspace");
                mSpgemmWorkspace = nullptr;
                mSpgemmCapacity = 0;
            }
            if (cudaMalloc(&mSpgemmWorkspace, bytes) != cudaSuccess)
                RAISE_ERROR(MemOpFailed, "Failed to allocate the SpGEMM workspace");
            mSpgemmCapacity = bytes;
            mSpgemmDevice = device;
        }
        workspace.data = mSpgemmWorkspace;
        return workspace;
    }

    void CudaInstance::allocateOnGpu(void*& ptr, size_t size) const {
        cudaError error;

        switch (mMemoryType) {
            case MemType::Default:
                error = cudaMalloc(&ptr, size);
                break;
            case MemType::Managed:
                error = cudaMallocManaged(&ptr, size, cudaMemAttachGlobal);
                break;
            default:
                RAISE_ERROR(MemOpFailed, "Failed to fined suitable allocator");
        }

        if (error != cudaSuccess) {
            std::string message = std::string{"Failed to allocate Gpu memory: "} + cudaGetErrorString(error);
            RAISE_ERROR(MemOpFailed, message);
        }

        mDeviceAllocCount++;
    }

    void CudaInstance::deallocateOnGpu(void* ptr) const {
        cudaError error = cudaFree(ptr);

        if (error != cudaSuccess) {
            std::string message = std::string{"Failed to deallocate Gpu memory: "} + cudaGetErrorString(error);
            RAISE_ERROR(MemOpFailed, message);
        }

        mDeviceAllocCount--;
    }

    void CudaInstance::syncHostDevice() const {
        cudaError error = cudaDeviceSynchronize();

        if (error != cudaSuccess) {
            std::string message = std::string{"Failed to synchronize host and device: "} + cudaGetErrorString(error);
            RAISE_ERROR(DeviceError, message);
        }
    }

    void CudaInstance::queryDeviceCapabilities(cuBool_DeviceCaps& deviceCaps) const {
        const unsigned long long KiB = 1024;

        int       device;
        cudaError error = cudaGetDevice(&device);

        if (error == cudaSuccess) {
            cudaDeviceProp deviceProp{};
            error = cudaGetDeviceProperties(&deviceProp, device);

            if (error == cudaSuccess) {
                strcpy(deviceCaps.name, deviceProp.name);
                deviceCaps.cudaSupported                = true;
                deviceCaps.managedMem                   = mMemoryType == MemType::Managed;
                deviceCaps.minor                        = deviceProp.minor;
                deviceCaps.major                        = deviceProp.major;
                deviceCaps.warp                         = deviceProp.warpSize;
                deviceCaps.globalMemoryKiBs             = deviceProp.totalGlobalMem / KiB;
                deviceCaps.sharedMemoryPerMultiProcKiBs = deviceProp.sharedMemPerMultiprocessor / KiB;
                deviceCaps.sharedMemoryPerBlockKiBs     = deviceProp.sharedMemPerBlock / KiB;
            }
        }
    }

    CudaInstance::MemType CudaInstance::getMemoryType() const {
        return mMemoryType;
    }

    bool CudaInstance::isCudaDeviceSupported() {
        int       device;
        cudaError error = cudaGetDevice(&device);
        return error == cudaSuccess;
    }

    void CudaInstance::allocate(void*& ptr, size_t size) const {
        ptr = malloc(size);
        CHECK_RAISE_ERROR(ptr != nullptr, MemOpFailed, "Failed to allocate memory on the CPU");
        mHostAllocCount++;
    }

    void CudaInstance::deallocate(void* ptr) const {
        CHECK_RAISE_ERROR(ptr != nullptr, InvalidArgument, "Passed null ptr to free");
        free(ptr);
        mHostAllocCount--;
    }

    CudaInstance& CudaInstance::getInstanceRef() {
        CHECK_RAISE_ERROR(gInstance != nullptr, InvalidState, "No instance in the system");
        return (CudaInstance&) *gInstance;
    }

    CudaInstance* CudaInstance::getInstancePtr() {
        return (CudaInstance*) gInstance;
    }

    bool CudaInstance::isInstancePresent() {
        return gInstance != nullptr;
    }

}// namespace cubool

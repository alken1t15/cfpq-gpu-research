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

    // Retain only released DeviceAllocator blocks. Requests and returns use
    // the same allocation size, even if a vector has since changed its length.
    struct CudaInstance::BlockCache {
        // Keep oversized requests from evicting frequently reused row offsets.
        static constexpr size_t limit = 128u << 20;
        static constexpr size_t slots = 16;

        static constexpr size_t extraLimit = 768u << 20;
        static constexpr size_t extraBudget = 1024u << 20;
        static constexpr size_t extraSlots = 2;
        static constexpr size_t reserve = 1u << 30;
        static_assert(extraLimit <= extraBudget, "A single block must fit");
        bool extraEnabled = true;

        // Both allocation and release receive the original request size.
        size_t capacity(size_t bytes) const {
            if (bytes > limit) {
                constexpr size_t unit = 16u << 20;
                static_assert(limit % unit == 0 && extraLimit % unit == 0, "Invalid oversized class");
                if (!extraEnabled || bytes > extraLimit)
                    return bytes;
                return (bytes + unit - 1) / unit * unit;
            }
            constexpr size_t small = 64u << 10, large = 1u << 20;
            constexpr size_t threshold = 16u << 20;
            static_assert(threshold % small == 0 && threshold % large == 0 && limit % large == 0,
                          "Cache must hold whole size classes");
            const auto step = bytes <= threshold ? small : large;
            return (bytes + step - 1) / step * step;
        }
        struct Block { void* ptr; size_t bytes; };
        Block spare[slots];
        Block extra[extraSlots];
        size_t extraCount = 0, extraBytes = 0;
        size_t count = 0, bytes = 0;
        cudaEvent_t marker = nullptr;

        ~BlockCache() {
            while (extraCount != 0)
                cudaFree(extra[--extraCount].ptr);
            while (count != 0)
                cudaFree(spare[--count].ptr);
            if (marker)
                cudaEventDestroy(marker);
        }

        void* remove(size_t i) {
            Block block = spare[i];
            bytes -= block.bytes;
            --count;
            for (; i < count; ++i)
                spare[i] = spare[i + 1];
            return block.ptr;
        }

        void discardOldest() {
            const auto error = cudaFree(spare[0].ptr);
            if (error != cudaSuccess)
                RAISE_ERROR(MemOpFailed, cudaGetErrorString(error));
            remove(0);
        }

        void* removeExtra(size_t i) {
            Block block = extra[i];
            extraBytes -= block.bytes;
            --extraCount;
            for (; i < extraCount; ++i)
                extra[i] = extra[i + 1];
            return block.ptr;
        }

        void discardOldestExtra() {
            const auto error = cudaFree(extra[0].ptr);
            if (error != cudaSuccess)
                RAISE_ERROR(MemOpFailed, cudaGetErrorString(error));
            removeExtra(0);
        }

        void discardExtra() {
            while (extraCount)
                discardOldestExtra();
        }

        bool orderReuse() {
            // Creating an event can initialize CUDA. Defer that work to
            // the first actual hit, after the first ordinary allocation.
            if (!marker) {
                cudaEvent_t created = nullptr;
                const auto error = cudaEventCreateWithFlags(&created, cudaEventDisableTiming);
                if (error == cudaErrorMemoryAllocation) {
                    cudaGetLastError();
                    return false;
                }
                if (error != cudaSuccess)
                    RAISE_ERROR(DeviceError, cudaGetErrorString(error));
                marker = created;
            }
            // All internal side streams are blocking. This legacy-stream
            // action orders earlier accesses before the next owner, even
            // if the two operators use different blocking streams.
            const auto status = cudaEventRecord(marker, cudaStreamLegacy);
            if (status != cudaSuccess)
                RAISE_ERROR(DeviceError, cudaGetErrorString(status));
            return true;
        }

        void* take(size_t size) {
            if (size > limit) {
                for (size_t i = 0; i < extraCount; ++i) {
                    if (extra[i].bytes == size) {
                        if (orderReuse())
                            return removeExtra(i);
                        discardExtra();
                        return nullptr;
                    }
                }
                // An intervening request of another size need not evict both
                // buffers. Leave headroom for allocations outside this cache.
                if (extraCount) {
                    size_t available, total;
                    const auto status = cudaMemGetInfo(&available, &total);
                    if (status != cudaSuccess)
                        RAISE_ERROR(DeviceError, cudaGetErrorString(status));
                    while (extraCount && (available < reserve || size > available - reserve)) {
                        available += extra[0].bytes;
                        discardOldestExtra();
                    }
                }
                return nullptr;
            }
            for (size_t i = 0; i < count; ++i) {
                if (spare[i].bytes == size)
                    return orderReuse() ? remove(i) : nullptr;
            }
            return nullptr;
        }

        bool putExtra(void* ptr, size_t size) {
            if (!extraEnabled || size > extraLimit)
                return false;
            while (extraCount == extraSlots || extraBytes + size > extraBudget)
                discardOldestExtra();
            size_t available, total;
            const auto status = cudaMemGetInfo(&available, &total);
            if (status != cudaSuccess)
                RAISE_ERROR(DeviceError, cudaGetErrorString(status));
            if (available < reserve || extraBytes + size > total / 4)
                return false;
            extra[extraCount++] = Block{ptr, size};
            extraBytes += size;
            return true;
        }

        void put(void* ptr, size_t size) {
            while (count == slots || bytes + size > limit)
                discardOldest();
            spare[count++] = Block{ptr, size};
            bytes += size;
        }
    };

    CudaInstance::CudaInstance(bool useManagedMemory) {
        mMemoryType = useManagedMemory ? Managed : Default;
#ifndef CUDA_API_PER_THREAD_DEFAULT_STREAM
        int devices = 0;
        if (mMemoryType == Default && cudaGetDeviceCount(&devices) == cudaSuccess && devices == 1)
            mBlocks.reset(new BlockCache);
#endif
        gInstance = this;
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
        std::lock_guard<std::mutex> guard(mAllocationMutex);
        cudaError error;

        switch (mMemoryType) {
            case MemType::Default: {
                const size_t requested = size;
                if (mBlocks) {
                    size = mBlocks->capacity(requested);
                    if (void* cached = mBlocks->take(size)) {
                        ptr = cached;
                        ++mDeviceAllocCount;
                        return;
                    }
                }
                error = cudaMalloc(&ptr, size);
                if (error == cudaErrorMemoryAllocation && mBlocks &&
                    (mBlocks->count || mBlocks->extraCount || (requested > BlockCache::limit && size != requested))) {
                    cudaGetLastError();
                    mBlocks->discardExtra();
                    // A retry with an unrounded size must never populate a rounded slot.
                    if (requested > BlockCache::limit) {
                        mBlocks->extraEnabled = false;
                        size = requested;
                    }
                    while (mBlocks->count)
                        mBlocks->discardOldest();
                    error = cudaMalloc(&ptr, size);
                }
                break;
            }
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

    void CudaInstance::deallocateOnGpu(void* ptr, size_t bytes) const {
        std::lock_guard<std::mutex> guard(mAllocationMutex);
        if (mBlocks && ptr && bytes) {
            const size_t size = mBlocks->capacity(bytes);
            if (size <= BlockCache::limit) {
                mBlocks->put(ptr, size);
                --mDeviceAllocCount;
                return;
            }
            if (mBlocks->putExtra(ptr, size)) {
                --mDeviceAllocCount;
                return;
            }
        }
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

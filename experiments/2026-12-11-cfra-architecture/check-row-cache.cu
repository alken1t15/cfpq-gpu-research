// Run against the single-device Release candidate. No profiler in this test.
#include <cuda_runtime.h>
#include <cuda/cuda_instance.hpp>
#include <cstdio>
#include <stdexcept>
#include <vector>

static void check(cudaError_t status) {
    if (status != cudaSuccess)
        throw std::runtime_error(cudaGetErrorString(status));
}

__global__ void storeLater(unsigned* dst, unsigned value) {
    auto start = clock64();
    while (clock64() - start < 150000) {}
    *dst = value;
}

__global__ void observe(const unsigned* src, unsigned value, unsigned* errors) {
    if (*src != value)
        atomicAdd(errors, 1u);
}

int main() {
    int devices = 0;
    check(cudaGetDeviceCount(&devices));
    if (devices != 1)
        throw std::runtime_error("Expected one visible device");
    cudaStream_t a, b;
    check(cudaStreamCreate(&a));
    check(cudaStreamCreate(&b));
    unsigned* errors;
    check(cudaMalloc(&errors, sizeof(*errors)));
    check(cudaMemset(errors, 0, sizeof(*errors)));
    constexpr size_t limit = 1u << 20;
    for (int repeat = 0; repeat < 2; ++repeat) {
        cubool::CudaInstance instance(false);
        // The same address moves from one blocking stream to another, with
        // outstanding writes and reads on each transition.
        for (unsigned i = 1; i <= 1024; ++i) {
            void* p = nullptr;
            instance.allocateOnGpu(p, sizeof(unsigned));
            storeLater<<<1, 1, 0, a>>>(static_cast<unsigned*>(p), i);
            instance.deallocateOnGpu(p, sizeof(unsigned));
            void* q = nullptr;
            instance.allocateOnGpu(q, sizeof(unsigned));
            if (p != q)
                throw std::runtime_error("Expected an exact-size hit");
            observe<<<1, 1, 0, b>>>(static_cast<unsigned*>(q), i, errors);
            instance.deallocateOnGpu(q, sizeof(unsigned));
        }
        check(cudaGetLastError());
        check(cudaDeviceSynchronize());
        // More than 16 live blocks, then FIFO eviction, a full budget and
        // a request larger than the entire budget. Check the last byte.
        for (size_t size : {size_t(257), limit - 1, limit, limit + 1}) {
            std::vector<void*> ptrs(19);
            for (size_t i = 0; i < ptrs.size(); ++i) {
                instance.allocateOnGpu(ptrs[i], size);
                check(cudaMemset(ptrs[i], int(i), size));
            }
            for (size_t i = 0; i < ptrs.size(); ++i) {
                unsigned char value = 0;
                check(cudaMemcpy(&value, static_cast<char*>(ptrs[i]) + size - 1,
                                 1, cudaMemcpyDeviceToHost));
                if (value != i)
                    throw std::runtime_error("Incorrect byte or overlapping live blocks");
                instance.deallocateOnGpu(ptrs[i], size);
            }
        }
    }
    unsigned failed = 0;
    check(cudaMemcpy(&failed, errors, sizeof(failed), cudaMemcpyDeviceToHost));
    check(cudaFree(errors));
    check(cudaStreamDestroy(a));
    check(cudaStreamDestroy(b));
    if (failed)
        throw std::runtime_error("Stale reads after reuse");
    std::puts("2048 cross-stream reads, 152 boundary checks OK");
}

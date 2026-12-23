// Link the same cuda_instance.o as the candidate with a deterministic CUDA shim
// for low-memory tests. The device build links the actual shared library.
#include <cuda/cuda_instance.hpp>
#include <cuda_runtime_api.h>
#include <cassert>
#include <cstdio>
#include <map>

#ifdef NDEBUG
#error These tests require assertions
#endif

constexpr size_t MiB = 1u << 20;
using cubool::CudaInstance;

#ifdef FAKE_CUDA
static size_t available = 4096 * MiB, total = 6144 * MiB;
static int devices = 1, markers = 0, events = 0;
static bool failEvent = false;
static std::map<void*, size_t> live;

extern "C" cudaError_t cudaGetDeviceCount(int* n) {
    *n = devices;
    return cudaSuccess;
}
extern "C" cudaError_t cudaMemGetInfo(size_t* freeBytes, size_t* all) {
    *freeBytes = available;
    *all = total;
    return cudaSuccess;
}
extern "C" cudaError_t cudaMalloc(void** ptr, size_t bytes) {
    if (bytes > available)
        return cudaErrorMemoryAllocation;
    *ptr = new char;
    live[*ptr] = bytes;
    available -= bytes;
    return cudaSuccess;
}
extern "C" cudaError_t cudaFree(void* ptr) {
    available += live.at(ptr);
    live.erase(ptr);
    delete static_cast<char*>(ptr);
    return cudaSuccess;
}
extern "C" cudaError_t cudaEventCreateWithFlags(cudaEvent_t* marker, unsigned flags) {
    if (failEvent)
        return cudaErrorMemoryAllocation;
    assert(flags == cudaEventDisableTiming);
    *marker = reinterpret_cast<cudaEvent_t>(&events);
    ++events;
    return cudaSuccess;
}
extern "C" cudaError_t cudaEventRecord(cudaEvent_t event, cudaStream_t stream) {
    assert(event && stream == cudaStreamLegacy);
    ++markers;
    return cudaSuccess;
}
extern "C" cudaError_t cudaEventDestroy(cudaEvent_t event) {
    assert(event && events == 1);
    --events;
    return cudaSuccess;
}
extern "C" cudaError_t cudaGetLastError() { return cudaSuccess; }

static void check(size_t budget, size_t request, size_t actual, bool keep) {
    available = budget;
    assert(live.empty());
    {
        CudaInstance gpu(false);
        void* p;
        gpu.allocateOnGpu(p, request);
        assert(live.at(p) == actual);
        gpu.deallocateOnGpu(p, request);
        assert(live.size() == size_t(keep));
    }
    assert(live.empty() && available == budget && !events);
}

int main() {
    const size_t n = 128 * MiB + 4;
    check(4096 * MiB, n, 144 * MiB, true);
    check(1024 * MiB, n, 144 * MiB, false);
    check(132 * MiB, n, n, false);  // unrounded retry
    check(4096 * MiB, 768 * MiB, 768 * MiB, true);
    check(4096 * MiB, 768 * MiB + 4, 768 * MiB + 4, false);
    total = 2048 * MiB;
    check(total, 513 * MiB, 528 * MiB, false);
    total = 6144 * MiB;
    devices = 2;
    check(4096 * MiB, n, n, false);
    devices = 1;
    {
        CudaInstance gpu(false);
        void *a, *b, *c;
        gpu.allocateOnGpu(a, n);
        gpu.allocateOnGpu(b, 4);
        gpu.deallocateOnGpu(a, n);
        gpu.deallocateOnGpu(b, 4);
        assert(live.size() == 2);
        gpu.allocateOnGpu(c, 144 * MiB);
        assert(a == c && markers == 1);
        gpu.deallocateOnGpu(c, 144 * MiB);
        gpu.allocateOnGpu(c, 144 * MiB + 4);
#ifdef TWO_SLOTS
        assert(live.size() == 3 && live.at(c) == 160 * MiB && markers == 1);
        gpu.deallocateOnGpu(c, 144 * MiB + 4);
        gpu.allocateOnGpu(c, n);
        assert(c == a && markers == 2);
        gpu.deallocateOnGpu(c, n);
        gpu.allocateOnGpu(c, 4);
        assert(c == b && markers == 3);
#else
        assert(live.size() == 2 && live.at(c) == 160 * MiB && markers == 1);
        gpu.deallocateOnGpu(c, 144 * MiB + 4);
        gpu.allocateOnGpu(c, 4);
        assert(c == b && markers == 2);
#endif
        gpu.deallocateOnGpu(c, 4);
        available = 0;  // external pressure, evict both caches and retry
        gpu.allocateOnGpu(c, 32 * MiB);
        assert(live.size() == 1 && live.at(c) == 32 * MiB);
        gpu.deallocateOnGpu(c, 32 * MiB);
    }
    assert(live.empty() && !events);
#ifdef TWO_SLOTS
    {
        CudaInstance gpu(false);
        void *a, *b, *c;
        available = 4096 * MiB;
        gpu.allocateOnGpu(a, 256 * MiB);
        gpu.deallocateOnGpu(a, 256 * MiB);
        gpu.allocateOnGpu(b, 768 * MiB);
        gpu.deallocateOnGpu(b, 768 * MiB);
        assert(live.size() == 2);
        gpu.allocateOnGpu(c, 272 * MiB);
        assert(live.size() == 3);
        gpu.deallocateOnGpu(c, 272 * MiB);
        // Both prior blocks must leave to satisfy the byte budget.
        assert(live.size() == 1 && live.at(c) == 272 * MiB);
        gpu.allocateOnGpu(a, 256 * MiB);
        gpu.deallocateOnGpu(a, 256 * MiB);
        gpu.allocateOnGpu(b, 160 * MiB);
        gpu.deallocateOnGpu(b, 160 * MiB);
        assert(live.size() == 2 && live.count(a) && live.count(b));
        // The next miss requires one eviction to preserve the reserve.
        available = 1024 * MiB;
        gpu.allocateOnGpu(c, 144 * MiB);
        assert(live.size() == 2 && live.count(b) && available >= 1024 * MiB);
        gpu.deallocateOnGpu(c, 144 * MiB);
        assert(live.size() == 2);
    }
    assert(live.empty() && !events);
#endif
    markers = 0;
    {
        CudaInstance gpu(false);
        void* p;
        available = 4096 * MiB;
        failEvent = true;
        for (int i = 0; i < 2; ++i) {
            gpu.allocateOnGpu(p, n);
            assert(live.size() == 1 && markers == 0);
            gpu.deallocateOnGpu(p, n);
        }
    }
    assert(live.empty() && !events);
    std::puts("OK simulated memory pressure, eviction, boundaries and event failure");
}
#else
int main() {
    CudaInstance gpu(false);
    unsigned char value = 0;
    for (size_t edge : {128 * MiB, 144 * MiB, 160 * MiB, 768 * MiB}) {
        for (int delta : {4, 0, -4, 4, 8, 0}) {
            const size_t n = edge + delta;
            void* p;
            gpu.allocateOnGpu(p, n);
            auto* last = static_cast<unsigned char*>(p) + n - 1;
            ++value;
            assert(cudaMemset(last, value, 1) == cudaSuccess);
            unsigned char copy = 0;
            assert(cudaMemcpy(&copy, last, 1, cudaMemcpyDeviceToHost) == cudaSuccess);
            assert(copy == value);
            gpu.deallocateOnGpu(p, n);
        }
    }
#ifdef TWO_SLOTS
    for (size_t n : {144 * MiB, 160 * MiB, 145 * MiB, 143 * MiB, 512 * MiB, 513 * MiB}) {
        void* p;
        gpu.allocateOnGpu(p, n);
        auto* last = static_cast<unsigned char*>(p) + n - 1;
        ++value;
        assert(cudaMemset(last, value, 1) == cudaSuccess);
        unsigned char copy = 0;
        assert(cudaMemcpy(&copy, last, 1, cudaMemcpyDeviceToHost) == cudaSuccess);
        assert(copy == value);
        gpu.deallocateOnGpu(p, n);
    }
#endif
    assert(cudaDeviceSynchronize() == cudaSuccess);
    std::printf("OK %u device boundary probes\n", unsigned(value));
}
#endif

// Linux diagnostic shim for the pinned baseline. Only used for attribution.
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>

template<typename F>
F original(const char* name) {
    auto p = dlsym(RTLD_NEXT, name);
    if (!p) std::abort();
    return reinterpret_cast<F>(p);
}

extern "C" void _ZNK6cubool12CudaInstance13allocateOnGpuERPvm(
        const void* self, void*& ptr, size_t bytes) {
    using Fn = void (*)(const void*, void*&, size_t);
    static auto allocate = original<Fn>("_ZNK6cubool12CudaInstance13allocateOnGpuERPvm");
    allocate(self, ptr, bytes);
    std::fprintf(stderr, "ALLOC %p %zu\n", ptr, bytes);
}

extern "C" void _ZNK6cubool12CudaInstance15deallocateOnGpuEPv(
        const void* self, void* ptr) {
    using Fn = void (*)(const void*, void*);
    static auto release = original<Fn>("_ZNK6cubool12CudaInstance15deallocateOnGpuEPv");
    std::fprintf(stderr, "FREE %p 0\n", ptr);
    release(self, ptr);
}

extern "C" bool _ZN6cubool12CudaInstance17tryScanRowOffsetsEPjm(
        void* self, unsigned* ptr, size_t count) {
    using Fn = bool (*)(void*, unsigned*, size_t);
    static auto scan = original<Fn>("_ZN6cubool12CudaInstance17tryScanRowOffsetsEPjm");
    std::fprintf(stderr, "SCAN %p %zu\n", static_cast<void*>(ptr), count * sizeof(*ptr));
    return scan(self, ptr, count);
}

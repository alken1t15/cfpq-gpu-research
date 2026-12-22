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

extern "C" void _ZNK6cubool12CudaInstance15deallocateOnGpuEPvm(
        const void* self, void* ptr, size_t bytes) {
    using Fn = void (*)(const void*, void*, size_t);
    static auto release = original<Fn>("_ZNK6cubool12CudaInstance15deallocateOnGpuEPvm");
    std::fprintf(stderr, "FREE %p %zu\n", ptr, bytes);
    release(self, ptr, bytes);
}

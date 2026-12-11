"""Check CUDA vector rebuilds, including managed allocations and empty inputs."""

import ctypes as C
import sys

lib = C.CDLL(sys.argv[1])
hint = C.c_uint
idx = C.c_uint
handle = C.c_void_p
index_array = C.POINTER(idx)
gpu_memory_managed = 2


def bind(name, *argtypes):
    func = getattr(lib, "cuBool_" + name)
    func.argtypes = argtypes
    func.restype = C.c_int

    def checked(*args):
        status = func(*args)
        if status != 0:
            raise RuntimeError(f"{name} returned {status}")
    return checked


initialize = bind("Initialize", hint)
finalize = bind("Finalize")
new = bind("Vector_New", C.POINTER(handle), idx)
build = bind("Vector_Build", handle, index_array, idx, hint)
nvals = bind("Vector_Nvals", handle, index_array)
extract = bind("Vector_ExtractValues", handle, index_array, index_array)
release = bind("Vector_Free", handle)

fixtures = [(0,), (1024, 17, 0, 17, 1024), tuple(range(1024, 0, -1)), (), (1024,)]
checks = 0
for memory_hint in (0, gpu_memory_managed):
    initialize(memory_hint)
    try:
        vector = handle()
        new(C.byref(vector), 1025)
        try:
            for entries in fixtures:
                expected = sorted(set(entries))
                build(vector, (idx * len(entries))(*entries), len(entries), 0)
                count = idx()
                nvals(vector, C.byref(count))
                assert count.value == len(expected)
                indices = (idx * count.value)()
                extract(vector, indices, C.byref(count))
                assert list(indices) == expected
                checks += 1
        finally:
            release(vector)
    finally:
        finalize()
print(f"{checks} exact vector rebuild comparisons passed")

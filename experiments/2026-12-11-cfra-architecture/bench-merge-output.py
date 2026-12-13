"""Separate, warmed EWiseAdd or MxM measurement. Not part of the end-to-end catalog."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

# (rows, total input elements, overlap). The last two cases are controls.
CASES = [(129, 32, False), (4096, 2048, True), (131073, 512, False),
         (16385, 8192, False), (16385, 8193, False), (4096, 16384, True)]
# Product: (rows, length of each nonempty B row, two identical B rows).
# The first case has no output, so its path is unchanged.
PRODUCTS = [(4096, 0, False), (129, 32, False), (131073, 16, True),
            (4096, 129, True), (4096, 4097, False), (4096, 5000, True)]
REPEATS = 256


def worker(library, product):
    gpu = C.CDLL("/usr/local/cuda-12.4/lib64/libcudart.so")
    lib = C.CDLL(str(library.resolve()))
    u, h = C.c_uint32, C.c_void_p
    ptr = C.POINTER(u)
    for name, args in dict(Initialize=[u], Finalize=[], Matrix_New=[C.POINTER(h), u, u],
                           Matrix_Free=[h], Matrix_Build=[h, ptr, ptr, u, u],
                           Matrix_Nvals=[h, ptr], Matrix_ExtractPairs=[h, ptr, ptr, ptr],
                           Matrix_EWiseAdd=[h, h, h, u], MxM=[h, h, h, u]).items():
        getattr(lib, "cuBool_" + name).argtypes = args

    def check(code):
        if code != 0:
            raise RuntimeError(code)

    def new(rows, cols, pairs):
        handle = h()
        check(lib.cuBool_Matrix_New(C.byref(handle), rows, cols))
        if pairs:
            length = len(pairs)
            i, j = zip(*sorted(pairs))
            check(lib.cuBool_Matrix_Build(handle, (u * length)(*i), (u * length)(*j), length, 0))
        return handle

    timings = []
    check(lib.cuBool_Initialize(0))
    for rows, size, overlap in (PRODUCTS if product else CASES):
        if product:
            left = {(rows - 1, 0), (rows - 1, 1)}
            right = {(k, j) for k in range(1 + int(overlap)) for j in range(size)} or {(2, 0)}
            expected = {(rows - 1, j) for j in range(size)}
            a, b, out = new(rows, 3, left), new(3, 65537, right), new(rows, 65537, set())
            operation = lib.cuBool_MxM
        else:
            left = {(i % rows, i) for i in range(0, size, 2)}
            right = left if overlap else {(i % rows, i) for i in range(1, size, 2)}
            expected = left | right
            a, b, out = [new(rows, size, pairs) for pairs in (left, right, set())]
            operation = lib.cuBool_Matrix_EWiseAdd
        for _ in range(16):
            check(operation(out, a, b, 0))
        check(gpu.cudaDeviceSynchronize())
        start = time.perf_counter_ns()
        for _ in range(REPEATS):
            check(operation(out, a, b, 0))
        check(gpu.cudaDeviceSynchronize())
        duration = time.perf_counter_ns() - start
        n = u()
        check(lib.cuBool_Matrix_Nvals(out, C.byref(n)))
        i, j = (u * n.value)(), (u * n.value)()
        if n.value:
            check(lib.cuBool_Matrix_ExtractPairs(out, i, j, C.byref(n)))
        if list(zip(i, j)) != sorted(expected):
            raise ValueError((rows, size, overlap))
        timings.append(dict(rows=rows, size=size, overlap=overlap, calls=REPEATS, ns=duration))
        for obj in (a, b, out):
            check(lib.cuBool_Matrix_Free(obj))
    check(lib.cuBool_Finalize())
    print(json.dumps(dict(sha256=hashlib.sha256(library.read_bytes()).hexdigest(), cases=timings)))


def main():
    product = sys.argv[1] == "--product"
    args = sys.argv[2:] if product else sys.argv[1:]
    if len(args) == 1:
        worker(Path(args[0]), product)
        return
    base, trial = args
    libraries = dict(baseline=base, candidate=trial)
    env = dict(os.environ)
    env.pop("LD_PRELOAD", None)
    for i in range(6):
        order = list(libraries)
        if i % 2:
            order.reverse()
        values = {}
        for side in order:
            cmd = [sys.executable, __file__] + (["--product"] if product else []) + [libraries[side]]
            values[side] = json.loads(subprocess.check_output(cmd, env=env, timeout=180))
        print(json.dumps(dict(pair=i + 1, order=order, variants=values)), flush=True)


if __name__ == "__main__":
    main()

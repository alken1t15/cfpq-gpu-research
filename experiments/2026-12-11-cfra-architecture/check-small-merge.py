"""Compare CSR union and accumulated products to sorted sets at the direct merge boundary."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import random
import sys


def cases():
    for k in (31, 32, 33, 63, 64, 65, 8191, 8192, 8193, 16384):
        yield f"skew-{k}", 129, k, {(128, j) for j in range(0, k, 2)}, {(128, j) for j in range(1, k, 2)}
    for rows in (1, 127, 128, 129, 16385):
        s = {(j % rows, j) for j in range(4096)}
        yield f"equal-{rows}", rows, 4096, s, s
    yield "empty", 1, 1, set(), set()
    yield "empty-left", 20, 33, set(), {(19, 32)}
    yield "overlap", 3, 10, {(0, 0), (0, 1), (2, 9)}, {(0, 1), (0, 2), (2, 9)}
    rng = random.Random(2179)
    for k in (129, 2048, 8191, 8192, 8193, 32768):
        for rows, cols in ((137, 256), (131073, 19)):
            def pairs(n):
                return {divmod(z, cols) for z in rng.sample(range(rows * cols), n)}
            yield f"random-{k}-{rows}", rows, cols, pairs(k // 3), pairs(k - k // 3)


def disjoint_cases():
    for label, rows, cols, a, b in cases():
        yield label, rows, cols, a, b - a
    # Either side of the warp-per-row threshold, including partial last blocks.
    for rows in (1, 3, 4, 5, 31, 32, 33):
        for diff in (-1, 0, 1):
            nnz = 32 * rows + diff
            a = {(i % rows, i // rows) for i in range(0, nnz, 2)}
            b = {(i % rows, i // rows) for i in range(1, nnz, 2)}
            yield f"warp-boundary-{rows}-{nnz}", rows, 33, a, b
    for rows in (31, 32, 33, 63, 64, 65, 1025):
        # Empty rows, one-sided rows and repeated changes of rank at the last row.
        n = 32769
        a = {(0, 0), (3, n - 1)} | {(rows-1, j) for j in range(0, n, 3)}
        b = {(1, 0), (2, n - 1)} | {(rows-1, j) for j in range(n) if j % 3}
        yield f"interleaved-{rows}", rows, n, a, b
        yield f"reverse-{rows}", rows, n, b, a
        yield f"empty-last-{rows}", rows, n, {(1, 0)}, {(1, 1), (2, 0)}


def main():
    disjoint = "--disjoint" in sys.argv[2:]
    path = Path(sys.argv[1]).resolve()
    lib = C.CDLL(str(path))
    word, handle = C.c_uint32, C.c_void_p
    ip = C.POINTER(word)
    for name, args in {
        "Initialize": [word], "Finalize": [],
        "Matrix_New": [C.POINTER(handle), word, word], "Matrix_Free": [handle],
        "Matrix_Build": [handle, ip, ip, word, word], "Matrix_Nvals": [handle, ip],
        "Matrix_ExtractPairs": [handle, ip, ip, ip],
        "Matrix_EWiseAdd": [handle, handle, handle, word], "MxM": [handle, handle, handle, word],
    }.items():
        getattr(lib, "cuBool_" + name).argtypes = args

    def call(name, *args):
        code = getattr(lib, "cuBool_" + name)(*args)
        if code:
            raise RuntimeError((name, code))

    def matrix(n, m, pairs):
        obj = handle()
        call("Matrix_New", C.byref(obj), n, m)
        allocated.append(obj)
        if pairs:
            i, j = zip(*sorted(pairs))
            array = word * len(i)
            call("Matrix_Build", obj, array(*i), array(*j), len(i), 0)
        return obj

    report = {}
    call("Initialize", 0)
    try:
        for label, rows, cols, a, b in (disjoint_cases() if disjoint else cases()):
            if disjoint and not a.isdisjoint(b):
                raise ValueError(label)
            expected = sorted(a | b)
            report[label] = []
            modes = ("add", "left", "right") if disjoint else ("add", "left", "right", "accumulate")
            for mode in modes:
                allocated = []
                try:
                    left, right = matrix(rows, cols, a), matrix(rows, cols, b)
                    if mode == "accumulate":
                        # A * I OR B. The identity has only the required diagonal entries.
                        identity = matrix(cols, cols, {(j, j) for _, j in a})
                        out = right
                        call("MxM", out, left, identity, 8)
                    else:
                        out = matrix(rows, cols, set()) if mode == "add" else (left if mode == "left" else right)
                        call("Matrix_EWiseAdd", out, left, right, 2048 if disjoint else 0)
                    n = word()
                    call("Matrix_Nvals", out, C.byref(n))
                    if n.value != len(expected):
                        raise ValueError((label, mode, n.value, len(expected)))
                    i, j = (word * n.value)(), (word * n.value)()
                    if n.value:
                        call("Matrix_ExtractPairs", out, i, j, C.byref(n))
                    if list(zip(i, j)) != expected:
                        raise ValueError((label, mode, "CSR order or coordinates"))
                    report[label].append(len(expected))
                finally:
                    for m in allocated:
                        call("Matrix_Free", m)
    finally:
        call("Finalize")
    print(json.dumps(dict(library_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          checks=sum(map(len, report.values())), cases=report)))


if __name__ == "__main__":
    main()

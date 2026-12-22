"""Check both widths, partial tiles and output aliasing against sorted set difference."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import random
import sys


def cases():
    yield "empty", 1, 1, set(), set()
    yield "empty-left", 20, 33, set(), {(19, 32)}
    yield "empty-right", 20, 33, {(19, 32)}, set()
    rng = random.Random(2179)
    for rows in (1, 3, 4, 5, 31, 32, 33):
        for delta in (-1, 0, 1):
            n = rows * 4 + delta
            a = {divmod(z, 65) for z in rng.sample(range(rows * 65), n)}
            b = {divmod(z, 65) for z in rng.sample(range(rows * 65), rows * 32)}
            yield f"random-{rows}-{n}", rows, 65, a, b
            yield f"disjoint-{rows}-{n}", rows, 65, a, b - a
            yield f"subset-{rows}-{n}", rows, 65, a, a | b
        for cols in (31, 32, 33, 63, 64, 65, 4097):
            a = {(rows - 1, j) for j in range(cols)}
            b = {(rows - 1, j) for j in range(0, cols, 3)}
            if rows > 1:
                a.add((0, 0))
                b.add((1, 1))
            yield f"skew-{rows}-{cols}", rows, cols, a, b


def check(path, inputs):
    path = Path(path).resolve()
    lib = C.CDLL(str(path))
    word, handle = C.c_uint32, C.c_void_p
    ip = C.POINTER(word)
    for name, args in {
        "Initialize": [word], "Finalize": [],
        "Matrix_New": [C.POINTER(handle), word, word], "Matrix_Free": [handle],
        "Matrix_Build": [handle, ip, ip, word, word], "Matrix_Nvals": [handle, ip],
        "Matrix_ExtractPairs": [handle, ip, ip, ip],
        "Matrix_EWiseMulInverted": [handle, handle, handle, word],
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
        for label, rows, cols, a, b in inputs:
            report[label] = []
            for mode in ("separate", "left", "right", "self"):
                allocated = []
                try:
                    left = matrix(rows, cols, a)
                    right = left if mode == "self" else matrix(rows, cols, b)
                    expected = [] if mode == "self" else sorted(a - b)
                    if mode == "separate":
                        out = matrix(rows, cols, {(rows - 1, 0)})
                    else:
                        out = right if mode == "right" else left
                    call("Matrix_EWiseMulInverted", out, left, right, 0)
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
    check(sys.argv[1], cases())

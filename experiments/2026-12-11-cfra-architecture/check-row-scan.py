"""Exercise repeated CSR scans, the size fallback and managed memory with exact relations."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import sys


def main():
    path = Path(sys.argv[1]).resolve()
    lib = C.CDLL(str(path))
    ix, matrix = C.c_uint32, C.c_void_p
    ip = C.POINTER(ix)
    for name, args in {
        "Initialize": [ix], "Finalize": [],
        "Matrix_New": [C.POINTER(matrix), ix, ix], "Matrix_Free": [matrix],
        "Matrix_Build": [matrix, ip, ip, ix, ix], "Matrix_Nvals": [matrix, ip],
        "Matrix_ExtractPairs": [matrix, ip, ip, ip],
        "Matrix_EWiseAdd": [matrix, matrix, matrix, ix],
        "Matrix_EWiseMulInverted": [matrix, matrix, matrix, ix],
        "MxM": [matrix, matrix, matrix, ix],
    }.items():
        getattr(lib, "cuBool_" + name).argtypes = args

    def call(name, *args):
        code = getattr(lib, "cuBool_" + name)(*args)
        if code:
            raise RuntimeError((name, code))

    def make(n, pairs):
        obj = matrix()
        call("Matrix_New", C.byref(obj), n, 67)
        allocated.append(obj)
        if pairs:
            i, j = zip(*sorted(pairs))
            array = ix * len(i)
            call("Matrix_Build", obj, array(*i), array(*j), len(i), 0)
        return obj

    def check(obj, expected):
        n = ix()
        call("Matrix_Nvals", obj, C.byref(n))
        if n.value != len(expected):
            raise ValueError((mode, rows, n.value, len(expected)))
        i, j = (ix * n.value)(), (ix * n.value)()
        if n.value:
            call("Matrix_ExtractPairs", obj, i, j, C.byref(n))
        if list(zip(i, j)) != sorted(expected):
            raise ValueError((mode, rows, "CSR order or coordinates"))
        records.append(n.value)

    report = []
    # Two lifetimes with normal memory, with a managed-memory instance between.
    for mode in (0, 2, 0):
        call("Initialize", mode)
        try:
            for rows in (1, 31, 32, 127, 128, 129, 2047, 2048, 262143, 2097152, 4194305, 65):
                records, allocated = [], []
                try:
                    a = {(r, j) for r in {0, rows // 2, rows - 1} for j in (0, 1, 20, 66)}
                    b = {(r, j) for r in {0, rows - 1} for j in (1, 2, 33)}
                    x, y = make(rows, a), make(rows, b)
                    ident = make(67, {(i, i) for i in range(67)})
                    out = make(rows, set())
                    call("Matrix_EWiseAdd", out, x, y, 0)
                    check(out, a | b)
                    call("Matrix_EWiseMulInverted", out, x, y, 0)
                    check(out, a - b)
                    call("MxM", out, y, ident, 8)
                    check(out, a | b)
                    call("Matrix_EWiseMulInverted", out, out, y, 0)
                    check(out, a - b)
                    call("MxM", out, x, ident, 0)
                    check(out, a)
                    call("Matrix_EWiseMulInverted", out, out, x, 0)
                    check(out, set())
                    report.append(dict(mode=mode, rows=rows, counts=records))
                finally:
                    for m in allocated:
                        call("Matrix_Free", m)
        finally:
            call("Finalize")
    print(json.dumps(dict(library_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          checks=sum(len(v["counts"]) for v in report), cases=report)))


if __name__ == "__main__":
    main()

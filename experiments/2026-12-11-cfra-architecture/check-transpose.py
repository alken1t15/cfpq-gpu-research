"""Exercise rectangular, aliased and repeated CUDA transposes, including mutation."""

import ctypes as C
from contextlib import ExitStack
import json
from pathlib import Path
import runpy
import sys


bench = runpy.run_path(str(Path(__file__).with_name("bench-primitives.py")))
bind, handle, index, indices = (bench[name] for name in ("bind", "HANDLE", "INDEX", "INDICES"))
lib = C.CDLL(str(Path(sys.argv[1]).resolve()))
initialize = bind(lib, "cuBool_Initialize", [index])
finalize = bind(lib, "cuBool_Finalize", [])
allocate = bind(lib, "cuBool_Matrix_New", [C.POINTER(handle), index, index])
free = bind(lib, "cuBool_Matrix_Free", [handle])
insert = bind(lib, "cuBool_Matrix_SetElement", [handle, index, index])
transpose = bind(lib, "cuBool_Matrix_Transpose", [handle, handle, index])
extract = bind(lib, "cuBool_Matrix_ExtractPairs", [handle, indices, indices, indices])
nvals = bind(lib, "cuBool_Matrix_Nvals", [handle, indices])


def verify(matrix, expected):
    size = index()
    nvals(matrix, C.byref(size))
    if size.value != len(expected):
        raise ValueError(f"Unexpected nnz {size.value}, expected {len(expected)}")
    rows, cols = (index * size.value)(), (index * size.value)()
    extract(matrix, rows, cols, C.byref(size))
    if list(zip(rows, cols)) != sorted(expected):
        raise ValueError("Wrong coordinates or order")


def main():
    initialize(0)
    checks = 0
    try:
        for rows, cols in [(1, 1), (1, 1025), (127, 33), (1025, 1), (4096, 4096)]:
            with ExitStack() as owned:
                a, b = handle(), handle()
                allocate(C.byref(a), rows, cols)
                owned.callback(free, a)
                allocate(C.byref(b), cols, rows)
                owned.callback(free, b)
                insert(b, 0, 0)
                expected = set()
                for batch in [(), ((0, 0), (rows-1, cols-1)),
                              [(row, cols//2) for row in range(rows)],
                              [(rows//2, col) for col in range(cols)]]:
                    for row, col in batch:
                        insert(a, row, col)
                        expected.add((row, col))
                    transpose(b, a, 0)
                    verify(b, {(col, row) for row, col in expected})
                    verify(a, expected)
                    transpose(a, b, 0)
                    verify(a, expected)
                    checks += 3
                if rows == cols:
                    transpose(a, a, 0)
                    verify(a, {(col, row) for row, col in expected})
                    checks += 1
    finally:
        finalize()
    print(json.dumps({"library": sys.argv[1], "passed": checks}))


if __name__ == "__main__":
    main()

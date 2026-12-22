"""Verify rectangular A AND NOT B and reject incompatible dimensions."""

import argparse
from contextlib import ExitStack
import ctypes as C
from pathlib import Path
import runpy


bench = runpy.run_path(str(Path(__file__).with_name("bench-primitives.py")))
bind, handle, index, indices = (bench[name] for name in ("bind", "HANDLE", "INDEX", "INDICES"))
SUCCESS = 0
# Older builds mapped InvalidArgument to the generic error status.
ERROR = 1
INVALID_ARGUMENT = 5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--reproduce", action="store_true", help="Expect the old library to accept the invalid call")
    parser.add_argument("--typed-errors", action="store_true", help="Expect CUBOOL_STATUS_INVALID_ARGUMENT")
    args = parser.parse_args()
    invalid = INVALID_ARGUMENT if args.typed_errors else ERROR
    lib = C.CDLL(str(args.library.resolve(strict=True)))
    initialize = bind(lib, "cuBool_Initialize", [index])
    finalize = bind(lib, "cuBool_Finalize", [])
    allocate = bind(lib, "cuBool_Matrix_New", [C.POINTER(handle), index, index])
    free = bind(lib, "cuBool_Matrix_Free", [handle])
    insert = bind(lib, "cuBool_Matrix_SetElement", [handle, index, index])
    extract = bind(lib, "cuBool_Matrix_ExtractPairs", [handle, indices, indices, indices])
    difference = lib.cuBool_Matrix_EWiseMulInverted
    difference.argtypes = [handle, handle, handle, index]
    difference.restype = C.c_int

    with ExitStack() as context:
        initialize(1 if args.cpu else 0)
        context.callback(finalize)

        def matrix(rows, cols):
            item = handle()
            allocate(C.byref(item), rows, cols)
            context.callback(free, item)
            return item

        a = matrix(2, 3)
        b = matrix(2, 5)
        out = matrix(2, 5)
        status = difference(out, a, b, 0)
        print(f"A 2x3, B 2x5, output 2x5: status {status}")
        assert status == (SUCCESS if args.reproduce else invalid)
        if args.reproduce:
            return

        out = matrix(2, 3)
        compatible = matrix(2, 3)
        wrong_rows = matrix(4, 3)
        insert(out, 1, 0)
        for result, left, right in ((out, a, b), (out, a, wrong_rows), (b, a, compatible)):
            assert difference(result, left, right, 0) == invalid

        rows, cols, size = (index * 2)(), (index * 2)(), index(2)
        extract(out, rows, cols, C.byref(size))
        assert size.value == 1 and (rows[0], cols[0]) == (1, 0)

        insert(a, 0, 0)
        insert(a, 1, 2)
        insert(compatible, 0, 0)
        assert difference(out, a, compatible, 0) == SUCCESS
        size.value = 2
        extract(out, rows, cols, C.byref(size))
        assert size.value == 1 and (rows[0], cols[0]) == (1, 2)
        print("Difference dimension and pair checks passed")


if __name__ == "__main__":
    main()

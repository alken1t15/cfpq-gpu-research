"""Verify output dimensions and empty CUDA inputs for ExtractRow/ExtractCol."""

import argparse
from contextlib import ExitStack
import ctypes as C
from pathlib import Path
import runpy


bench = runpy.run_path(str(Path(__file__).with_name("bench-primitives.py")))
bind, handle, index, indices = (bench[name] for name in ("bind", "HANDLE", "INDEX", "INDICES"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--materialize-output", action="store_true")
    parser.add_argument("--case", choices=("dimensions", "empty-row", "empty-col"), required=True)
    parser.add_argument("--reproduce", action="store_true")
    args = parser.parse_args()
    lib = C.CDLL(str(args.library.resolve(strict=True)))
    initialize = bind(lib, "cuBool_Initialize", [index])
    finalize = bind(lib, "cuBool_Finalize", [])
    matrix_new = bind(lib, "cuBool_Matrix_New", [C.POINTER(handle), index, index])
    matrix_free = bind(lib, "cuBool_Matrix_Free", [handle])
    matrix_set = bind(lib, "cuBool_Matrix_SetElement", [handle, index, index])
    vector_new = bind(lib, "cuBool_Vector_New", [C.POINTER(handle), index])
    vector_free = bind(lib, "cuBool_Vector_Free", [handle])
    vector_set = bind(lib, "cuBool_Vector_SetElement", [handle, index])
    vector_nrows = bind(lib, "cuBool_Vector_Nrows", [handle, indices])
    vector_nvals = bind(lib, "cuBool_Vector_Nvals", [handle, indices])

    with ExitStack() as context:
        initialize(1 if args.cpu else 0)
        context.callback(finalize)
        matrix = handle()
        matrix_new(C.byref(matrix), 2, 3)
        context.callback(matrix_free, matrix)
        if args.case == "dimensions":
            matrix_set(matrix, 0, 0)

        axes = ("Row", "Col") if args.case == "dimensions" else ("Row" if args.case == "empty-row" else "Col",)
        for axis in axes:
            length = 1 if args.case == "dimensions" else (3 if axis == "Row" else 2)
            vec = handle()
            vector_new(C.byref(vec), length)
            context.callback(vector_free, vec)
            vector_set(vec, 0)
            if args.materialize_output:
                initial = index()
                vector_nvals(vec, C.byref(initial))
                assert initial.value == 1
            extract = getattr(lib, "cuBool_Matrix_Extract" + axis)
            extract.argtypes, extract.restype = [handle, handle, index, index], C.c_int
            status = extract(vec, matrix, 0, 0)
            print(f"{args.case}, {axis}: status {status}", flush=True)
            if args.reproduce and args.case == "empty-row":
                assert status != 0
                continue
            size, count = index(), index()
            vector_nrows(vec, C.byref(size))
            vector_nvals(vec, C.byref(count))
            print(f"output length {size.value}, entries {count.value}", flush=True)
            if args.case == "dimensions":
                assert (status, size.value, count.value) == (
                    (0, 3 if axis == "Row" else 2, 1) if args.reproduce else (1, 1, 1)
                )
            elif args.reproduce:
                assert (status, size.value, count.value) == (0, 0, 0)
            else:
                assert (status, size.value, count.value) == (0, length, 0)


if __name__ == "__main__":
    main()

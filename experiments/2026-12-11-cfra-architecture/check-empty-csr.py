"""Check reductions and submatrix extraction of a fresh CUDA matrix."""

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
    parser.add_argument("--single-row", action="store_true", help="Run only the smallest reduction case")
    args = parser.parse_args()
    lib = C.CDLL(str(args.library.resolve(strict=True)))
    initialize = bind(lib, "cuBool_Initialize", [index])
    finalize = bind(lib, "cuBool_Finalize", [])
    matrix_new = bind(lib, "cuBool_Matrix_New", [C.POINTER(handle), index, index])
    matrix_free = bind(lib, "cuBool_Matrix_Free", [handle])
    matrix_set = bind(lib, "cuBool_Matrix_SetElement", [handle, index, index])
    matrix_nvals = bind(lib, "cuBool_Matrix_Nvals", [handle, indices])
    vector_new = bind(lib, "cuBool_Vector_New", [C.POINTER(handle), index])
    vector_free = bind(lib, "cuBool_Vector_Free", [handle])
    vector_nvals = bind(lib, "cuBool_Vector_Nvals", [handle, indices])
    reduce_matrix = bind(lib, "cuBool_Matrix_Reduce2", [handle, handle, index])
    reduce_vector = bind(lib, "cuBool_Matrix_Reduce", [handle, handle, index])
    submatrix = bind(lib, "cuBool_Matrix_ExtractSubMatrix", [handle, handle, index, index, index, index, index])

    def require_empty(nvals, matrix, operation, rows):
        count = index()
        nvals(matrix, C.byref(count))
        if count.value != 0:
            raise ValueError(f"{operation} on {rows} empty rows produced {count.value} entries")

    with ExitStack() as context:
        initialize(0)
        context.callback(finalize)
        for rows in (1,) if args.single_row else (1, 3, 257, 16_384):
            with ExitStack() as matrices:
                empty, column, vector = handle(), handle(), handle()
                matrix_new(C.byref(empty), rows, 5)
                matrices.callback(matrix_free, empty)
                matrix_new(C.byref(column), rows, 1)
                matrices.callback(matrix_free, column)
                # The operation must overwrite an old output as well.
                matrix_set(column, rows - 1, 0)
                reduce_matrix(column, empty, 0)
                require_empty(matrix_nvals, column, "Reduce2", rows)
                if args.single_row:
                    continue
                vector_new(C.byref(vector), rows)
                matrices.callback(vector_free, vector)
                reduce_vector(vector, empty, 0)
                require_empty(vector_nvals, vector, "Reduce", rows)
                submatrix(column, empty, 0, 4, rows, 1, 0)
                require_empty(matrix_nvals, column, "ExtractSubMatrix", rows)
                print(f"Empty CSR checks passed for {rows} rows", flush=True)


if __name__ == "__main__":
    main()

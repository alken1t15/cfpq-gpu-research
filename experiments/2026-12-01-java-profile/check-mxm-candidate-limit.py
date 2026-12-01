"""Verify oversized intermediate products are rejected before allocation."""
import ctypes
import sys

lib = ctypes.CDLL(sys.argv[1])
index = ctypes.c_uint32
handle = ctypes.c_void_p
signatures = {
    "Initialize": [index],
    "Finalize": [],
    "Matrix_New": [ctypes.POINTER(handle), index, index],
    "Matrix_Free": [handle],
    "Matrix_Build": [handle, ctypes.POINTER(index), ctypes.POINTER(index), index, index],
    "Matrix_Nvals": [handle, ctypes.POINTER(index)],
    "MxM": [handle, handle, handle, index],
}
for name, signature in signatures.items():
    function = getattr(lib, "cuBool_" + name)
    function.argtypes = signature
    function.restype = ctypes.c_int


def call(name, *args):
    status = getattr(lib, "cuBool_" + name)(*args)
    if status != 0:
        raise RuntimeError(f"{name} returned {status}")


handles = []


def matrix(rows, columns, entries, row_indices, column_indices):
    result = handle()
    call("Matrix_New", ctypes.byref(result), rows, columns)
    handles.append(result)
    indices = index * entries
    call("Matrix_Build", result, indices(*row_indices), indices(*column_indices), entries, 4 | 256)
    return result


call("Initialize", 0)
try:
    width = 6000
    row_nnz = 2500
    right = matrix(2, width, row_nnz * 2, (i // row_nnz for i in range(row_nnz * 2)),
                   (i % row_nnz for i in range(row_nnz * 2)))
    for rows in (430_000, 860_000):
        left = matrix(rows, 2, rows * 2, (i // 2 for i in range(rows * 2)),
                      (i % 2 for i in range(rows * 2)))
        result = matrix(rows, width, 1, [0], [width - 1])
        status = lib.cuBool_MxM(result, left, right, 8)
        size = index()
        call("Matrix_Nvals", result, ctypes.byref(size))
        if status != 1 or size.value != 1:
            raise RuntimeError(f"{rows * row_nnz * 2} candidates: status {status}, nvals {size.value}")
        print(f"{rows * row_nnz * 2} candidates rejected; accumulated matrix preserved")
finally:
    for matrix_handle in reversed(handles):
        call("Matrix_Free", matrix_handle)
    call("Finalize")

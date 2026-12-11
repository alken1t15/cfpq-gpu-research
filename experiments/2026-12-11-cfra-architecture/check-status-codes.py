"""Check typed cuBool failures, recovery and subsequent valid calls."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import sys


def main(path):
    lib = C.CDLL(str(path.resolve()))
    handle, index = C.c_void_p, C.c_uint32
    handles = C.POINTER(handle)
    lib.cuBool_Matrix_New.argtypes = [handles, index, index]
    lib.cuBool_Matrix_Free.argtypes = [handle]
    lib.cuBool_Matrix_Nvals.argtypes = [handle, C.POINTER(index)]
    lib.cuBool_MxM_AccumulateSharedRight.argtypes = [handles, handles, handle, index]
    codes = {}
    if lib.cuBool_Initialize(0):
        raise RuntimeError("cuBool initialization failed")
    try:
        m = handle()
        codes["zero_rows"] = lib.cuBool_Matrix_New(C.byref(m), 0, 4)
        if m.value or lib.cuBool_Matrix_New(C.byref(m), 4, 4):
            raise RuntimeError("Expected failed creation followed by a valid matrix")
        try:
            values = index()
            codes["null_matrix"] = lib.cuBool_Matrix_Nvals(None, C.byref(values))
            batch = (handle * 17)(*[m] * 17)
            codes["excess_width"] = lib.cuBool_MxM_AccumulateSharedRight(batch, batch, m, 17)
            if lib.cuBool_Matrix_Nvals(m, C.byref(values)) != 0 or values.value != 0:
                raise RuntimeError("Failure did not preserve the matrix")
        finally:
            if lib.cuBool_Matrix_Free(m):
                raise RuntimeError("Could not free matrix")
    finally:
        if lib.cuBool_Finalize():
            raise RuntimeError("Could not finalize cuBool")
    print(json.dumps(dict(library=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          expected=5, actual=codes, recovered=True)))
    return int(any(code != 5 for code in codes.values()))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))

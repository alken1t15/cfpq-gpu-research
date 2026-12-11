"""Check exact pair sets for the CUDA shared-right path and its alias fallback."""
import ctypes as C
from pathlib import Path
import sys


def main(library):
    lib = C.CDLL(str(Path(library).resolve()))
    index, handle = C.c_uint, C.c_void_p
    ip, hp = C.POINTER(index), C.POINTER(handle)
    signatures = {
        "Initialize": [index], "Finalize": [],
        "Matrix_New": [hp, index, index], "Matrix_Free": [handle],
        "Matrix_SetElement": [handle, index, index], "Matrix_Nvals": [handle, ip],
        "Matrix_ExtractPairs": [handle, ip, ip, ip],
        "MxM_AccumulateSharedRight": [hp, hp, handle, index],
    }
    for name, signature in signatures.items():
        getattr(lib, "cuBool_" + name).argtypes = signature

    def call(name, *args):
        status = getattr(lib, "cuBool_" + name)(*args)
        if status:
            raise RuntimeError((name, status))

    allocated = []

    def matrix(rows, cols, pairs):
        obj = handle()
        call("Matrix_New", C.byref(obj), rows, cols)
        allocated.append(obj)
        for i, j in pairs:
            call("Matrix_SetElement", obj, i, j)
        return obj

    def check(obj, expected):
        size = index()
        call("Matrix_Nvals", obj, C.byref(size))
        rows, cols = (index * size.value)(), (index * size.value)()
        if size.value:
            call("Matrix_ExtractPairs", obj, rows, cols, C.byref(size))
        assert size.value == len(expected) and set(zip(rows, cols)) == expected

    def batch(destinations, left, right):
        count = len(left)
        call("MxM_AccumulateSharedRight", (handle * count)(*destinations),
             (handle * count)(*left), right, count)

    call("Initialize", 0)
    try:
        rows, cols = 2048, 4097
        relation = {(0, 0), (0, 2)} | {(1, j) for j in range(33)} | {(2, j) for j in range(cols)}
        right = matrix(4, cols, relation)
        operands = [{(1, 0), (3, 1), (2047, 2), (2047, 0)}, {(256, 3)}, {(128, 0), (2000, 1)}]
        left = [matrix(rows, 4, pairs) for pairs in operands]
        initial = {(1, 0), (1024, 17)}
        target = matrix(rows, cols, initial)
        empty_product = matrix(rows, cols, initial)
        separate = matrix(rows, cols, set())
        batch([target, empty_product, target, separate] + [empty_product] * 12,
              left + [left[0]] + [left[1]] * 12, right)

        def product(pairs):
            return {(i, j) for i, k in pairs for x, j in relation if k == x}

        check(target, initial | product(operands[0]) | product(operands[2]))
        check(empty_product, initial)
        check(separate, product(operands[0]))

        # The second multiplication reads the entries accumulated by the first.
        right = matrix(3, 3, {(0, 1), (1, 2)})
        first = matrix(rows, 3, {(1, 0)})
        intermediate = matrix(rows, 3, set())
        final = matrix(rows, 3, set())
        batch([intermediate, final], [first, intermediate], right)
        check(intermediate, {(1, 1)})
        check(final, {(1, 2)})
        # Crossing 32 entries changes the number of blocks assigned to an input.
        # The last input is just below the maximum size for a 1 MiB workspace.
        widths = [1, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 511, 512, 1025, 2047]
        right_pairs = {(0, 0), (1, 0), (2, 1)} | {(3, j) for j in range(34)}
        shared = matrix(4, 34, right_pairs)
        inputs, outputs, answers = [], [], []
        for j, width in enumerate(widths):
            n = 128 * width + j
            # A row crossing a block boundary must be counted only once.
            pairs = {(n - 1 - width // 2 + (i + 1) // 2, i % 4) for i in range(width)}
            inputs.append(matrix(n, 4, pairs))
            outputs.append(matrix(n, 34, set()))
            answers.append({(r, c) for r, k in pairs for t, c in right_pairs if t == k})
        batch(outputs, inputs, shared)
        for obj, answer in zip(outputs, answers):
            check(obj, answer)
        # Error codes for excessive width are checked separately in check-status-codes.py.
        print("21 exact relations OK")
    finally:
        for obj in reversed(allocated):
            call("Matrix_Free", obj)
        call("Finalize")


if __name__ == "__main__":
    main(sys.argv[1])

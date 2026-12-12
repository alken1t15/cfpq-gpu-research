"""Check exact pair sets for the CUDA shared-right path and its alias fallback."""
import ctypes as C
from pathlib import Path
import sys


def main(library, *, mixed=False):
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
    if mixed:
        signatures["MxM_AccumulateBatch"] = [hp, hp, hp, index]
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
        if not mixed:
            return

        def mixed_batch(dst, a, b, status=0):
            assert len(dst) == len(a) == len(b)
            array = handle * len(dst)
            actual = lib.cuBool_MxM_AccumulateBatch(array(*dst), array(*a), array(*b), len(dst))
            if actual != status:
                raise RuntimeError((actual, status))

        # Mix shapes, empty products and the global bin, including a repeated output.
        widths = [1, 2, 31, 32, 33, 64, 65, 128, 256, 511, 512, 1024, 2048, 4096, 4097, 4097]
        dst, a, b, refs = [], [], [], []
        for i, width in enumerate(widths):
            k = 2 + i
            a.append(matrix(rows, k, {(i, k-1)}))
            row = 0 if i in (0, 3, 10) else k-1
            b.append(matrix(k, width, {(row, j) for j in range(width)}))
            seed = {(rows-1, width-1)}
            dst.append(matrix(rows, width, seed) if i != 15 else dst[-1])
            refs.append(seed if i != 15 else refs[-1])
            if row == k-1:
                refs[-1].update((i, j) for j in range(width))
        mixed_batch(dst, a, b)
        for obj, expected in zip(dst[:-1], refs[:-1]):
            check(obj, expected)

        # A destination becomes a right operand later in the same call.
        mid = matrix(rows, 3, {(2, 2)})
        read_mid = matrix(rows, rows, {(5, 1), (6, 2)})
        last = matrix(rows, 3, set())
        mixed_batch([mid, last], [first, read_mid], [right, mid])
        check(mid, {(1, 1), (2, 2)})
        check(last, {(5, 1), (6, 2)})

        # Empty right operand falls back to ordinary multiplication.
        empty = matrix(3, 3, set())
        mixed_batch([last, last], [first, first], [empty, right])
        check(last, {(1, 1), (5, 1), (6, 2)})
        mixed_batch([], [], [])
        mixed_batch([last] * 17, [first] * 17, [right] * 17, 5)
        mixed_batch([last], [first], [None], 5)
        fresh = matrix(rows, 3, set())
        mixed_batch([fresh, last], [first, first], [right, read_mid], 5)
        check(fresh, set())
        mixed_batch([fresh], [first], [right])
        check(fresh, {(1, 1)})
        print("20 mixed exact checks OK, including alias and recovery")
    finally:
        for obj in reversed(allocated):
            call("Matrix_Free", obj)
        call("Finalize")


if __name__ == "__main__":
    main(sys.argv[1], mixed="--mixed" in sys.argv[2:])

"""Check the cuBool device row union against exact scalar Boolean products."""
import argparse
import ctypes as ct
from pathlib import Path
import random


def check(status, expected=0):
    if status != expected:
        raise RuntimeError(f"cuBool status {status}, expected {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    lib = ct.CDLL(str(parser.parse_args().gpu_build.resolve() / "cuBool/cubool/libcubool.so"))
    index, handle = ct.c_uint32, ct.c_void_p
    matrices = []

    def upload(n, m, edges):
        mat = handle()
        check(lib.cuBool_Matrix_New(ct.byref(mat), n, m))
        matrices.append(mat)
        if edges:
            rows, cols = zip(*edges)
            buf = index * len(edges)
            check(lib.cuBool_Matrix_Build(mat, buf(*rows), buf(*cols), len(edges), 0))
        return mat

    def verify(mat, expected):
        nnz = index()
        check(lib.cuBool_Matrix_Nvals(mat, ct.byref(nnz)))
        buf = index * max(nnz.value, 1)
        rows, cols = buf(), buf()
        if nnz.value:
            check(lib.cuBool_Matrix_ExtractPairs(mat, rows, cols, ct.byref(nnz)))
        if list(zip(rows, cols))[:nnz.value] != sorted(expected):
            raise ValueError(f"Unexpected result of size {nnz.value}, expected {len(expected)}")

    def trial(rows, products, status=0):
        seed = {(0, 0), (rows - 1, 15)}
        acc = upload(rows, 16, seed)
        left, right = [], []
        expected = set(seed)
        for a, b in products:
            left.append(upload(rows, 600, a))
            right.append(upload(600, 16, b))
            if not status:
                expected.update((i, j) for i, k in a for u, j in b if k == u)
        buf = handle * len(left)
        for _ in range(2):  # union is idempotent and a retry cannot change the destination
            check(lib.cuBool_MxM_TryRowUnion(acc, buf(*left), buf(*right), len(left)), status)
            verify(acc, expected)
        for mat in matrices:
            check(lib.cuBool_Matrix_Free(mat))
        matrices.clear()

    def difference(edges, base, tail):
        x, y, z, dst = (upload(129, 128, pairs) for pairs in (edges, base, tail, {(0, 0)}))
        for result in (dst, x):
            check(lib.cuBool_Matrix_DifferenceUnion(result, x, y, z))
            verify(result, edges - base - tail)
        verify(y, base)
        verify(z, tail)
        check(lib.cuBool_Matrix_DifferenceUnion(y, x, y, z), 5)
        verify(y, base)
        for mat in matrices:
            check(lib.cuBool_Matrix_Free(mat))
        matrices.clear()

    check(lib.cuBool_Initialize(0))
    try:
        # Exact boundary, overflow, oversized workspace, excessive traversal and invalid batch.
        for width in (0, 1, 8, 9):
            trial(128, [({(0, 2)}, {(2, j) for j in range(width)})], 8 if width > 8 else 0)
        trial(29127, [({(1, 1)}, {(1, 1)})], 8)
        trial(129, [({(0, i) for i in range(513)}, {(0, 2)})], 8)
        trial(128, [(set(), set())] * 17, 5)
        rng = random.Random(4901)
        for n in (1, 127, 128, 129, 2808, 29126):
            for size in (1, 2, 16):
                products = []
                for i in range(size):
                    a = {(rng.randrange(n), rng.randrange(9)) for _ in range(16)}
                    b = {(rng.randrange(9), rng.randrange(8)) for _ in range(12)}
                    products.append((a, b))
                trial(n, products)
        acc = upload(2, 2, {(1, 1)})
        buf = (handle * 1)(acc)
        check(lib.cuBool_MxM_TryRowUnion(acc, buf, buf, 1), 5)
        verify(acc, {(1, 1)})
        print("26 row-union cases passed, including retries and unchanged outputs on rejection")
        check(lib.cuBool_Matrix_Free(matrices.pop()))
        if hasattr(lib, "cuBool_Matrix_DifferenceUnion"):
            # Wider than ELL, with the same inner ID in two blocks.
            trial(29127, [({(0, 3)}, {(3, j) for j in range(13)}), ({(1, 3)}, {(3, 14)})])
            trial(128, [({(0, 0)}, {(0, 5)}), (set(), set()), ({(1, 0)}, {(0, 6)})])
            for width in (1, 3, 4, 33, 99):
                edges = {(i, j) for i in range(129) for j in range(width)}
                a = {(i, j) for i, j in edges if (i+j) % 3 == 0}
                b = {(i, j) for i, j in edges if j % 4 == 0}
                for base, tail in ((a, b), (a, edges-a), (a, set()), (set(), b),
                                   ({(1, 126)}, {(2, 127)})):
                    difference(edges, base, tail)
            print("2 additional CSR block cases and 25 double-mask cases passed in both output modes")
    finally:
        for mat in matrices:
            check(lib.cuBool_Matrix_Free(mat))
        check(lib.cuBool_Finalize())


if __name__ == "__main__":
    main()

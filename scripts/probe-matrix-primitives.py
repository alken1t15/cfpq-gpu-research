"""Small independent, distinct-output probes for CPU/GPU primitive semantics."""
import argparse
import ctypes as C
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('library')
    parser.add_argument('--gpu', action='store_true')
    parser.add_argument('--difference-boundaries', action='store_true')
    parser.add_argument('--disjoint-union', action='store_true')
    args = parser.parse_args()
    lib = C.CDLL(args.library)
    h, ix = C.c_void_p, C.c_uint
    signatures = {'cuBool_Initialize': [ix], 'cuBool_Finalize': [],
        'cuBool_Matrix_New': [C.POINTER(h), ix, ix], 'cuBool_Matrix_Free': [h],
        'cuBool_Matrix_Build': [h, C.POINTER(ix), C.POINTER(ix), ix, ix],
        'cuBool_Matrix_Nvals': [h, C.POINTER(ix)],
        'cuBool_Matrix_ExtractPairs': [h, C.POINTER(ix), C.POINTER(ix), C.POINTER(ix)]}
    operations = ('cuBool_Matrix_EWiseAdd', 'cuBool_Matrix_EWiseMult',
                  'cuBool_Matrix_EWiseMulInverted', 'cuBool_MxM')
    for name in operations:
        signatures[name] = [h, h, h, ix]
    for name, signature in signatures.items():
        getattr(lib, name).argtypes, getattr(lib, name).restype = signature, C.c_int
    def call(name, *args):
        status = getattr(lib, name)(*args)
        assert status == 0, (name, status)
    cases = [(set(), set()), ({(0, 1)}, set()), (set(), {(1, 2)}),
             ({(0, 1)}, {(1, 2)}), ({(0, 1), (1, 2)}, {(0, 1)}),
             ({(1, 0), (1, 1), (2, 0), (2, 2)}, {(0, 0), (1, 1), (2, 1), (2, 2)})]
    fixtures = [(3, a, b, operations, 2, 0) for a, b in cases]
    if args.difference_boundaries:
        difference = ("cuBool_Matrix_EWiseMulInverted",)
        a = {(row, col) for row in (0, 3, 4, 31, 32, 127, 128)
             for col in range(2 * row + 1)}
        b = {(row, col) for row in (0, 4, 32, 127)
             for col in range(0, 1025, 3)}
        fixtures.extend((1025, left, right, difference, 2, 0)
                        for left, right in ((a, b), (b, a), (a, a), (a, set())))
        disjoint = {(row, 1024) for row in (0, 31, 32, 127, 128)}
        fixtures.extend((1025, a, mask, difference, alias, 0)
                        for mask in (b, set(), disjoint, a) for alias in (0, 1))
        # Exercise removal counters on multiple blocks and the final partial block.
        dense_rows = {(row, col) for row in range(129) for col in range(17)}
        across_blocks = {(row, row % 17) for row in range(129)}
        last_row = {(128, 16)}
        fixtures.extend((129, dense_rows, mask, difference, alias, 0)
                        for mask in (across_blocks, last_row, dense_rows) for alias in (0, 1))
    if args.disjoint_union:
        union = (operations[0],)
        disjoint_hint = 2048
        a = {(r, c) for r in (0, 4, 31, 32, 127, 128)
             for c in range(0, 1024, 2) if c <= 8 * r}
        b = {(r, c) for r in (1, 4, 31, 33, 127, 128)
             for c in range(1, 1024, 2) if c <= 8 * r}
        fixtures.extend((1025, left, right, union, alias, disjoint_hint)
                        for left, right in ((a, b), (a, set()), (set(), b), (set(), set()))
                        for alias in (0, 1, 2))
    call('cuBool_Initialize', 0 if args.gpu else 1)
    results = []
    try:
        for size, a, b, selected, output, hints in fixtures:
            if selected == operations:
                expected = [a | b, a & b, a - b, {(u, w) for u, v in a for x, w in b if v == x}]
            elif selected == (operations[0],):
                expected = [a | b]
            else:
                expected = [a - b]
            for name, wanted in zip(selected, expected):
                matrices = []
                try:
                    for pairs in (a, b, set()):
                        matrix = h()
                        call('cuBool_Matrix_New', C.byref(matrix), size, size)
                        matrices.append(matrix)
                        if pairs:
                            items = sorted(pairs)
                            rows = (ix * len(items))(*(p[0] for p in items))
                            cols = (ix * len(items))(*(p[1] for p in items))
                            call('cuBool_Matrix_Build', matrix, rows, cols, len(items), 0)
                    call(name, matrices[output], matrices[0], matrices[1], hints)
                    n = ix()
                    call('cuBool_Matrix_Nvals', matrices[output], C.byref(n))
                    rows, cols = (ix * n.value)(), (ix * n.value)()
                    call('cuBool_Matrix_ExtractPairs', matrices[output], rows, cols, C.byref(n))
                    actual = set(zip(rows, cols))
                    results.append(dict(operation=name, output=output, hints=hints, a=sorted(a), b=sorted(b),
                                        expected=sorted(wanted), actual=sorted(actual), passed=actual == wanted and n.value == len(wanted)))
                finally:
                    for matrix in matrices:
                        call('cuBool_Matrix_Free', matrix)
    finally:
        call('cuBool_Finalize')
    print(json.dumps(dict(library=args.library, gpu=args.gpu, total=len(results),
                         passed=sum(r['passed'] for r in results), results=results), indent=2))
    return 0 if all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())

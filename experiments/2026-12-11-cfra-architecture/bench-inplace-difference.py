import argparse
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import runpy
from statistics import median
from time import perf_counter_ns


parser = argparse.ArgumentParser()
parser.add_argument("library", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
base = runpy.run_path("experiments/2026-12-11-cfra-architecture/bench-primitives.py")
bind, h, ix, ptr = (base[k] for k in ("bind", "HANDLE", "INDEX", "INDICES"))
lib = C.CDLL(str(args.library.resolve()))
cuda = C.CDLL(base["RUNTIME"])
initialize = bind(lib, "cuBool_Initialize", [ix])
finalize = bind(lib, "cuBool_Finalize", [])
allocate = bind(lib, "cuBool_Matrix_New", [C.POINTER(h), ix, ix])
release = bind(lib, "cuBool_Matrix_Free", [h])
build = bind(lib, "cuBool_Matrix_Build", [h, ptr, ptr, ix, ix])
duplicate = bind(lib, "cuBool_Matrix_Duplicate", [h, C.POINTER(h)])
difference = bind(lib, "cuBool_Matrix_EWiseMulInverted", [h, h, h, ix])
extract = bind(lib, "cuBool_Matrix_ExtractPairs", [h, ptr, ptr, ptr])
synchronize = bind(cuda, "cudaDeviceSynchronize", [])


def fixtures():
    yield "sparse", 185421, 256, [(row, col) for row in range(0, 185421, 32) for col in range(4)]
    yield "dense_rows", 32768, 64, [(row, col) for row in range(32768) for col in range(16)]


with ExitStack() as context, args.output.open("x", buffering=1) as output:
    initialize(0)
    context.callback(finalize)
    for shape, rows, cols, a in fixtures():
        with ExitStack() as matrices:
            def matrix(pairs):
                result = h()
                allocate(C.byref(result), rows, cols)
                matrices.callback(release, result)
                r, c = zip(*pairs)
                build(result, (ix * len(r))(*r), (ix * len(c))(*c), len(r), 0)
                return result

            stable_a = matrix(a)
            for kind, b in (
                ("disjoint_mask", [(row, col + 32) for row, col in a]),
                ("partial_overlap", [(row, col) for row, col in a if col % 2 == 0]),
                ("all_removed", a),
            ):
                mask = matrix(b)
                expected = sorted(set(a).difference(b))
                samples = []
                for i in range(14):
                    target = h()
                    duplicate(stable_a, C.byref(target))
                    try:
                        synchronize()
                        started = perf_counter_ns()
                        difference(target, target, mask, 0)
                        synchronize()
                        elapsed_ms = (perf_counter_ns() - started) / 1e6
                        if i >= 3:
                            samples.append(elapsed_ms)
                        if i == 0:
                            count = ix(len(expected))
                            r, c = (ix * count.value)(), (ix * count.value)()
                            extract(target, r, c, C.byref(count))
                            assert count.value == len(expected) and list(zip(r, c)) == expected
                    finally:
                        release(target)
                print(json.dumps(dict(shape=shape, case=kind, kept=len(expected), samples_ms=samples,
                                      median_ms=median(samples))), file=output)

"""Check CUDA cuBool operations against sets and time direct API calls."""

import argparse
from collections import defaultdict
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import random
from statistics import median
from time import perf_counter_ns


HANDLE = C.c_void_p
INDEX = C.c_uint32
INDICES = C.POINTER(INDEX)
RUNTIME = "/usr/local/cuda-12.4/targets/x86_64-linux/lib/libcudart.so"


def bind(lib, name, args):
    function = getattr(lib, name)
    function.argtypes = args
    function.restype = C.c_int

    def invoke(*values):
        status = function(*values)
        if status:
            raise RuntimeError(f"{name} returned {status}")

    return invoke


def product(left, right):
    rows = defaultdict(list)
    for row, col in right:
        rows[row].append(col)
    return {(row, col) for row, shared in left for col in rows[shared]}


def fixtures():
    rng = random.Random(20261211)

    def sample(n, entries):
        return {divmod(offset, n) for offset in rng.sample(range(n * n), entries)}

    n, k = 16384, 7919
    left = sample(n, 32_768)
    yield "singleton_hit", n, left | {(i, k) for i in range(0, n, 8)}, {(k, n - 1)}
    yield "singleton_miss", n, {(row, col) for row, col in left if col != k}, {(k, n - 1)}
    yield "short_rows", 16384, {(i, i) for i in range(16384)}, {(i, i ^ 1) for i in range(16384)}
    yield "sparse", 4096, sample(4096, 12_288), sample(4096, 16_384)
    yield "dense", 256, sample(256, 12_288), sample(256, 24_576)
    n = 2048
    yield "skewed", n, sample(n, 6144) | {(0, col) for col in range(n)}, (
        sample(n, 6144) | {(row, col) for row in (0, 7, 37, 127) for col in range(n)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--repeats", type=int, default=15)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    cu = C.CDLL(str(args.library.resolve()))
    cuda = C.CDLL(RUNTIME)
    init = bind(cu, "cuBool_Initialize", [INDEX])
    close = bind(cu, "cuBool_Finalize", [])
    alloc = bind(cu, "cuBool_Matrix_New", [C.POINTER(HANDLE), INDEX, INDEX])
    free = bind(cu, "cuBool_Matrix_Free", [HANDLE])
    build = bind(cu, "cuBool_Matrix_Build", [HANDLE, INDICES, INDICES, INDEX, INDEX])
    nvals = bind(cu, "cuBool_Matrix_Nvals", [HANDLE, INDICES])
    extract = bind(cu, "cuBool_Matrix_ExtractPairs", [HANDLE, INDICES, INDICES, INDICES])
    mxm = bind(cu, "cuBool_MxM", [HANDLE, HANDLE, HANDLE, INDEX])
    add = bind(cu, "cuBool_Matrix_EWiseAdd", [HANDLE, HANDLE, HANDLE, INDEX])
    diff = bind(cu, "cuBool_Matrix_EWiseMulInverted", [HANDLE, HANDLE, HANDLE, INDEX])
    transpose = bind(cu, "cuBool_Matrix_Transpose", [HANDLE, HANDLE, INDEX])
    block = bind(cu, "cuBool_Matrix_ExtractSubMatrix", [HANDLE, HANDLE, INDEX, INDEX, INDEX, INDEX, INDEX])
    create = bind(cuda, "cudaEventCreate", [C.POINTER(HANDLE)])
    destroy = bind(cuda, "cudaEventDestroy", [HANDLE])
    record = bind(cuda, "cudaEventRecord", [HANDLE, HANDLE])
    synchronize = bind(cuda, "cudaEventSynchronize", [HANDLE])
    elapsed = bind(cuda, "cudaEventElapsedTime", [C.POINTER(C.c_float), HANDLE, HANDLE])

    with ExitStack() as context:
        init(0)
        context.callback(close)
        before, after = HANDLE(), HANDLE()
        for event in (before, after):
            create(C.byref(event))
            context.callback(destroy, event)
        with args.out.open("x", buffering=1) as output:
            for name, n, left, right in fixtures():
                with ExitStack() as matrices:
                    def matrix(size, pairs=()):
                        handle = HANDLE()
                        alloc(C.byref(handle), size, size)
                        matrices.callback(free, handle)
                        if pairs:
                            rows, cols = zip(*sorted(pairs))
                            buffer = INDEX * len(rows)
                            build(handle, buffer(*rows), buffer(*cols), len(rows), 0)
                        return handle

                    a, b, result, sub = matrix(n, left), matrix(n, right), matrix(n), matrix(n // 4)
                    empty = matrix(n)
                    count = INDEX()
                    width = n // 4
                    cases = (
                        ("multiply", mxm, (result, a, b, 0), product(left, right), result),
                        ("multiply_empty", mxm, (result, a, empty, 0), set(), result),
                        ("union", add, (result, a, b, 0), left | right, result),
                        ("difference", diff, (result, a, b, 0), left - right, result),
                        ("difference_equal", diff, (result, a, a, 0), set(), result),
                        ("transpose", transpose, (result, a, 0), {(c, r) for r, c in left}, result),
                        ("block", block, (sub, a, width, width, width, width, 0),
                         {(r-width, c-width) for r, c in left if width <= r < 2*width and width <= c < 2*width}, sub),
                        ("nvals", nvals, (a, C.byref(count)), left, a),
                    )
                    for op, call, values, expected, target in cases:
                        spans, host = [], []
                        call(*values)
                        for _ in range(args.repeats):
                            record(before, None)
                            start = perf_counter_ns()
                            call(*values)
                            host.append((perf_counter_ns() - start) / 1e6)
                            record(after, None)
                            synchronize(after)
                            duration = C.c_float()
                            elapsed(C.byref(duration), before, after)
                            spans.append(duration.value)
                        nvals(target, C.byref(count))
                        rows, cols = (INDEX * count.value)(), (INDEX * count.value)()
                        extract(target, rows, cols, C.byref(count))
                        if count.value != len(expected) or set(zip(rows, cols)) != expected:
                            raise ValueError(f"{name}: incorrect {op} coordinates")
                        report = dict(case=name, operation=op, n=n, left=len(left), right=len(right),
                                      output=count.value, host_ms=host, event_span_ms=spans,
                                      host_median_ms=median(host), event_span_median_ms=median(spans))
                        print(json.dumps(report), file=output)


if __name__ == "__main__":
    main()

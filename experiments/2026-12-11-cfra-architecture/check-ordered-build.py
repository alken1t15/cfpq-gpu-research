"""Validate and time cuBool CSR import and first materialization of deferred inserts."""

import ctypes as C
from contextlib import ExitStack
import json
from pathlib import Path
import runpy
import shlex
from statistics import median
import subprocess
import sys
from time import perf_counter_ns


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/gpu-name-push-support/cuBool/cubool"
bench = runpy.run_path(str(Path(__file__).with_name("bench-primitives.py")))
bind, handle, index, indices = (bench[name] for name in ("bind", "HANDLE", "INDEX", "INDICES"))


def build_candidate(out):
    target = BASE / "CMakeFiles/cubool.dir"
    flags = []
    for line in (target / "flags.make").read_text().splitlines():
        if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    source = ROOT / "src/cfra/cuBool/cubool/sources/utils/data_utils.cpp"
    obj = out / "data_utils.o"
    link = shlex.split((target / "link.txt").read_text())
    subprocess.run([link[0], *flags, "-c", str(source), "-o", str(obj)], cwd=BASE, check=True)
    link[link.index("CMakeFiles/cubool.dir/sources/utils/data_utils.cpp.o")] = str(obj)
    link[link.index("-o") + 1] = str(out / "libcubool.so")
    subprocess.run(link, cwd=BASE, check=True)


def measure(library, out):
    lib = C.CDLL(str(library.resolve()))
    initialize = bind(lib, "cuBool_Initialize", [index])
    finalize = bind(lib, "cuBool_Finalize", [])
    allocate = bind(lib, "cuBool_Matrix_New", [C.POINTER(handle), index, index])
    release = bind(lib, "cuBool_Matrix_Free", [handle])
    insert = bind(lib, "cuBool_Matrix_SetElement", [handle, index, index])
    build = bind(lib, "cuBool_Matrix_Build", [handle, indices, indices, index, index])
    nvals = bind(lib, "cuBool_Matrix_Nvals", [handle, indices])
    extract = bind(lib, "cuBool_Matrix_ExtractPairs", [handle, indices, indices, indices])
    n = 185421
    fixtures = {
        "single": [(n - 1, 0)],
        "ordered": [(row, col) for row in range(0, n, 1000) for col in (1, 3, 7)],
        "diagonal": [(row, row) for row in range(n)],
        "duplicates": [(0, 1), (0, 1), (1, 1), (1, 1), (n - 1, 0)],
        "unordered": [(n - 1, 0), (1, 3), (1, 0), (0, 1), (1, 3)],
    }
    with ExitStack() as context:
        initialize(0)
        context.callback(finalize)
        with out.open("x", buffering=1) as results:
            for name, pairs in fixtures.items():
                buffer = index * len(pairs)
                rows, cols = (buffer(*values) for values in zip(*pairs))
                expected = sorted(set(pairs))
                for mode in ("build", "commit"):
                    samples = []
                    for repeat in range(12):
                        matrix, size = handle(), index()
                        allocate(C.byref(matrix), n, n)
                        try:
                            if mode == "commit":
                                for row, col in pairs:
                                    insert(matrix, row, col)
                            start = perf_counter_ns()
                            if mode == "build":
                                build(matrix, rows, cols, len(pairs), 0)
                            nvals(matrix, C.byref(size))
                            duration = (perf_counter_ns() - start) / 1e6
                            if repeat:
                                samples.append(duration)
                            if size.value != len(expected):
                                raise ValueError(f"Unexpected count on {name}")
                            if repeat == 0:
                                ii, jj = (index * size.value)(), (index * size.value)()
                                extract(matrix, ii, jj, C.byref(size))
                                if list(zip(ii, jj)) != expected:
                                    raise ValueError(f"Incorrect CSR content on {name}")
                        finally:
                            release(matrix)
                    print(json.dumps(dict(case=name, mode=mode, nnz=len(expected), median_ms=median(samples),
                                          samples_ms=samples)), file=results)


def main():
    out = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 4:
        measure(Path(sys.argv[2]), out / sys.argv[3])
        return
    out.mkdir()
    build_candidate(out)
    for name, folder in (("base1", BASE), ("trial1", out), ("trial2", out), ("base2", BASE)):
        subprocess.run([sys.executable, __file__, out, folder / "libcubool.so", name + ".jsonl"], check=True)
    print("All CSR build and materialization comparisons passed")


if __name__ == "__main__":
    main()

"""Record host-visible operand shapes from the current CUDA library."""
import collections
import csv
import json
from pathlib import Path
import runpy
import shlex
import subprocess
from tempfile import TemporaryDirectory

root = Path.cwd()
arch = root / "experiments/2026-12-11-cfra-architecture"
run = runpy.run_path(str(arch / "run-cfra.py"))
build = root / "src/cfra/build-gpu-cuda124"
lib = build / "cuBool/cubool"
out = root / "data/flpq-all/architecture-2026-12-11/cuda-direct-small-mxm"
census = out / "census"
census.mkdir()
source = root / "src/cfra/cuBool/cubool/sources/cuda/cuda_matrix_multiply.cu"
local_source = census / source.name
marker = "        // SpGEMM needs the destination CSR only when it has values to merge."
code = source.read_text()
assert code.count(marker) == 1
local_source.write_text("#include <cstdio>\n" + code.replace(marker, """        std::fprintf(stderr, "MXMSHAPE;%u;%u;%u;%u;%u\\n",
                     M, a->getNcols(), N, a->getNvals(), b->getNvals());

""" + marker))
target = lib / "CMakeFiles/cubool.dir"
flags = []
for line in (target / "flags.make").read_text().splitlines():
    if line.startswith(("CUDA_DEFINES =", "CUDA_INCLUDES =", "CUDA_FLAGS =")):
        flags.extend(shlex.split(line.split("=", 1)[1]))
obj = census / "multiply.o"
subprocess.run(
    ["/usr/local/cuda-12.4/bin/nvcc", "-forward-unknown-to-host-compiler", "-ccbin=/usr/bin/g++-11",
     *flags, "-x", "cu", "-c", str(local_source), "-o", str(obj)],
    cwd=lib, check=True, timeout=180,
)
link = shlex.split((target / "link.txt").read_text())
link[link.index("CMakeFiles/cubool.dir/sources/cuda/cuda_matrix_multiply.cu.o")] = str(obj)
link[link.index("-o") + 1] = str(census / "libcubool.so")
subprocess.run(link, cwd=lib, check=True, timeout=180)

with run["PROFILE"].with_name("store-filter-cases.csv").open(newline="") as cases:
    grammars = {row["graph"]: row["grammar"] for row in csv.DictReader(cases)}
grammars["gson"] = "java_points_to.cnf"
results = {}
for graph in ("jiaozi", "avrora", "jsonpath", "apache", "arch", "luindex", "gson"):
    with TemporaryDirectory() as work:
        arguments, expected, _ = run["prepare"](graph, Path(work), grammars[graph])
        run["run"](build / "cfra", arguments, census / graph, expected, library_dir=census)
    counters = collections.Counter()
    for line in (census / graph / "stderr").read_text().splitlines():
        if not line.startswith("MXMSHAPE;"):
            continue
        rows, _, cols, left, right = map(int, line.split(";")[1:])
        counters["calls"] += 1
        for bound in (1, 2, 4, 8, 16, 32, 64):
            if min(cols, right) <= bound:
                counters[f"right_bound_le_{bound}"] += 1
                counters[f"right_bound_le_{bound}_rows"] += rows
                counters[f"right_bound_le_{bound}_left_nnz"] += left
    results[graph] = dict(counters)
    print(graph, dict(counters), flush=True)
    (census / "summary.json").write_text(json.dumps(results, indent=2) + "\n")

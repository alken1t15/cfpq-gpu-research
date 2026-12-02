"""Count empty CUDA products by expanded rule on avrora."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
after_load_filter = "--after-load-filter" in sys.argv[1:]
by_phase = after_load_filter or "--by-phase" in sys.argv[1:]
timed = by_phase or "--timed" in sys.argv[1:]
name = "avrora-after-load-filter-mxm-timing" if after_load_filter else (
    "avrora-both-filters-mxm-timing" if by_phase else (
        "avrora-filtered-mxm-timing" if timed else "avrora-empty-mxm"))
out = data / name
source = root / "build" / f"{name}-src"
build = root / "build" / name
if build.exists() or source.exists():
    raise RuntimeError("Preserve earlier diagnostic builds")
out.mkdir()
shutil.copytree(root / "src/cfra", source, ignore=shutil.ignore_patterns("build", "build-*", ".git"))

def add(path, anchor, text, count):
    original = path.read_text()
    if original.count(anchor) != count:
        raise ValueError(f"Unexpected instrumentation anchor in {path}")
    path.write_text("#include <cstdio>\n" + original.replace(anchor, text))

add(source / "src/incremental_algo/incremental_algo.cpp", '            CB_CHECK(cuBool_MxM(',
    '            std::fprintf(stderr, "RULE %s %s %s\\n", a.c_str(), b.c_str(), c.c_str());\n'
    + ('            const auto mxm_start = std::chrono::steady_clock::now();\n' if timed else '') +
    '            CB_CHECK(cuBool_MxM(', 2)
if timed:
    path = source / "src/incremental_algo/incremental_algo.cpp"
    code = path.read_text()
    anchor = '            tmp.invalidate(a);'
    if code.count(anchor) != 2:
        raise ValueError("Unexpected MxM completion anchor")
    if by_phase:
        log_anchor = 'std::fprintf(stderr, "RULE %s %s %s'
        if code.count(log_anchor) != 2:
            raise ValueError("Unexpected MxM phase anchors")
        first, left_phase, right_phase = code.split(log_anchor)
        code = (first + log_anchor.replace("RULE ", "RULE MxDelta ") + left_phase
                + log_anchor.replace("RULE ", "RULE DeltaxM ") + right_phase)
    path.write_text(code.replace(anchor, '''            std::fprintf(stderr, "MXM_NS %lld\\n",
                static_cast<long long>(std::chrono::duration_cast<std::chrono::nanoseconds>(
                    std::chrono::steady_clock::now() - mxm_start).count()));
''' + anchor))
anchor = '            reuse_global_hash_table(res.row_index, col_index, res.global_hash_table_state);'
add(source / "cuBool/deps/nsparse-um/include/nsparse/spgemm.h", anchor,
    anchor + '\n            std::fprintf(stderr, "PRODUCT %zu\\n", static_cast<size_t>(col_index.size()));', 1)

with (out / "build.log").open("wb") as log:
    subprocess.run(["cmake", "-S", str(source), "-B", str(build), "-DCMAKE_BUILD_TYPE=Release",
                    "-DCMAKE_C_COMPILER=gcc-13", "-DCMAKE_CXX_COMPILER=g++-13",
                    "-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc",
                    "-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11", "-DCMAKE_CUDA_ARCHITECTURES=86",
                    "-DCUBOOL_WITH_CUDA=ON", "-DCUBOOL_WITH_SEQUENTIAL=OFF",
                    "-DCUBOOL_BUILD_TESTS=OFF", "-DCUBOOL_COPY_TO_PY_PACKAGE=OFF"],
                   check=True, timeout=180, stdout=log, stderr=subprocess.STDOUT)
    subprocess.run(["cmake", "--build", str(build), "-j2"], check=True, timeout=600,
                   stdout=log, stderr=subprocess.STDOUT)
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
query = "java_points_to.cnf"
with TemporaryDirectory() as work:
    graph, grammars = runner["prepare"](data / "6.0.0/graph/avrora.tar.gz", "avrora", {query}, Path(work))
    reference = json.loads((data / "airflow-luindex-night/gpu-avrora/manifest.json").read_text())["inputs"]
    actual = {"graph.txt": runner["sha256"](graph), query: runner["sha256"](grammars[query])}
    if actual != reference:
        raise ValueError("Avrora input hashes differ")
    status = runner["run_case"]([str(build / "cfra"), "--graph", str(graph), "--grammar", str(grammars[query]),
                                 "--algo", "incremental"], 21532, 900,
                                out / "avrora.stdout", out / "avrora.stderr", build)
    print(status, flush=True)
    if status[0] != "pass":
        raise RuntimeError(status)

calls = Counter()
products = Counter()
empty = Counter()
total_ns = Counter()
empty_ns = Counter()
pending = None
product_empty = False
for line in (out / "avrora.stderr").read_text().splitlines():
    if line.startswith("RULE "):
        pending = re.sub(r"_i_\d+", "_i", line[5:])
        calls[pending] += 1
        product_empty = False
    elif line.startswith("PRODUCT "):
        if pending is None:
            raise ValueError("Unmatched CUDA product")
        products[pending] += 1
        product_empty = line.split()[1] == "0"
        empty[pending] += product_empty
        if not timed:
            pending = None
    elif line.startswith("MXM_NS "):
        if pending is None:
            raise ValueError("Unmatched timing")
        elapsed = int(line.split()[1])
        total_ns[pending] += elapsed
        if product_empty:
            empty_ns[pending] += elapsed
        pending = None
if not products:
    raise ValueError("No CUDA products recorded")
rows = [dict(rule=rule, calls=n, cuda_products=products[rule], empty=empty[rule])
        for rule, n in calls.most_common()]
if timed:
    for row in rows:
        rule = row["rule"]
        row.update(mxm_ns=total_ns[rule], empty_mxm_ns=empty_ns[rule])
(out / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")
print(f"Calls {calls.total()}, CUDA products {products.total()}, empty {empty.total()}", flush=True)
for row in sorted(rows, key=lambda row: -row.get("empty_mxm_ns", row["empty"]))[:10]:
    print(row, flush=True)

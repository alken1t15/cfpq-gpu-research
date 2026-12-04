"""Attribute CUDA synchronization to marked cuBool source statements on avrora."""
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
graph_name = "luindex" if "--luindex" in sys.argv[1:] else "avrora"
expected_pairs = {"avrora": 21532, "luindex": 9677}[graph_name]
out = data / f"{graph_name}-buffer-waits"
source = root / "build/avrora-buffer-waits-src"
build = root / "build/avrora-buffer-waits"
nvtx = Path("/opt/nvidia/nsight-systems/2026.1.3/target-linux-x64/nvtx/include")
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
reuse_build = graph_name == "luindex"
if not reuse_build and (not (nvtx / "nvtx3/nvToolsExt.h").is_file() or source.exists() or build.exists()):
    raise RuntimeError("NVTX headers are missing or a diagnostic build already exists")
out.mkdir()
if not reuse_build:
    shutil.copytree(root / "src/cfra", source, ignore=shutil.ignore_patterns("build", "build-*", ".git"))
headers = (
    "cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h",
    "cuBool/deps/nsparse-um/include/nsparse/detail/fill_nz.h",
    "cuBool/deps/nsparse-um/include/nsparse/detail/merge.h",
    "cuBool/cubool/sources/cuda/kernels/spewisemultinverted.cuh",
    "cuBool/cubool/sources/cuda/kernels/spmerge.cuh",
)
statement = re.compile(
    r"(?m)^( +)((?:thrust::(?:exclusive_scan|fill)\(|(?:util::)?resize_and_fill_\w+\(|"
    r"\w+\.resize\(|(?:container_t|ContainerType)<\w+> (?!operator\b)\w+\()[^;]+;)")
baseline = json.loads((data / "avrora-buffer-waits/manifest.json").read_text()) if reuse_build else None
labels = baseline["labels"] if reuse_build else {}
for relative in (() if reuse_build else headers):
    path = source / relative
    content = path.read_text()

    def mark(match):
        indent, code = match.groups()
        line = content.count("\n", 0, match.start()) + 1
        label = f"{path.name}:{line}"
        labels[label] = " ".join(code.split())
        return f'{indent}nvtxRangePushA("{label}");\n{indent}{code}\n{indent}nvtxRangePop();'

    path.write_text("#include <nvtx3/nvToolsExt.h>\n" + statement.sub(mark, content))

configure = ["cmake", "-S", str(source), "-B", str(build), "-DCMAKE_BUILD_TYPE=Release",
             "-DCMAKE_C_COMPILER=gcc-13", "-DCMAKE_CXX_COMPILER=g++-13",
             "-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc",
             "-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11", "-DCMAKE_CUDA_ARCHITECTURES=86",
             f"-DCMAKE_CUDA_FLAGS=-I{nvtx}", "-DCUBOOL_WITH_CUDA=ON",
             "-DCUBOOL_WITH_SEQUENTIAL=OFF", "-DCUBOOL_BUILD_TESTS=OFF",
             "-DCUBOOL_COPY_TO_PY_PACKAGE=OFF"]
if reuse_build:
    runner["verify_hashes"](baseline["builds"])
else:
    with (out / "build.log").open("wb") as log:
        for command in (configure, ["cmake", "--build", str(build), "-j2"]):
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=900)

query = "java_points_to.cnf"
library = build / "cuBool/cubool/libcubool.so"
env = dict(os.environ, LD_LIBRARY_PATH=str(library.parent))
env.pop("LD_PRELOAD", None)
with TemporaryDirectory() as work:
    graph, grammars = runner["prepare"](
        data / f"6.0.0/graph/{graph_name}.tar.gz", graph_name, {query}, Path(work))
    inputs = {"graph.txt": runner["sha256"](graph), query: runner["sha256"](grammars[query])}
    expected = json.loads((data / f"airflow-luindex-night/gpu-{graph_name}/manifest.json").read_text())["inputs"]
    if inputs != expected:
        raise ValueError(f"{graph_name} input hashes differ")
    trace = ["nsys", "profile", "--trace=cuda,nvtx", "--sample=none", "--cpuctxsw=none",
             f"--output={out / 'cuda'}", str(build / "cfra"), "--graph", str(graph),
             "--grammar", str(grammars[query]), "--algo", "incremental"]
    (out / "manifest.json").write_text(json.dumps({
        "source_commit": baseline["source_commit"] if reuse_build else subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True).strip(),
        "inputs": inputs, "labels": labels, "trace": trace, "configure": configure,
        "builds": {str(p.relative_to(root)): runner["sha256"](p) for p in (build / "cfra", library)},
    }, indent=2))
    with (out / "cuda.stdout").open("wb") as stdout, (out / "cuda.stderr").open("wb") as stderr:
        subprocess.run(trace, env=env, stdout=stdout, stderr=stderr, timeout=900, check=True)
    if not re.search(rf"^#SEdges: {expected_pairs}$", (out / "cuda.stdout").read_text(), re.MULTILINE):
        raise RuntimeError("CUDA trace gave a wrong answer")
    subprocess.run(["nsys", "export", "--type=sqlite", f"--output={out / 'cuda.sqlite'}",
                    str(out / "cuda.nsys-rep")], timeout=900, check=True)

with sqlite3.connect(out / "cuda.sqlite") as db:
    ranges = iter(db.execute("""
        SELECT e.globalTid, e.start, e.end, coalesce(e.text, s.value)
        FROM NVTX_EVENTS e LEFT JOIN StringIds s ON s.id=e.textId
        WHERE e.end IS NOT NULL AND e.endGlobalTid IS NULL
        ORDER BY e.globalTid, e.start
    """))
    active_range = next(ranges, None)
    summary = defaultdict(lambda: {"calls": 0, "ns": 0})
    for thread, start, end in db.execute("""
        SELECT r.globalTid, r.start, r.end
        FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
        WHERE s.value LIKE 'cudaStreamSynchronize%' ORDER BY r.globalTid, r.start
    """):
        while active_range and (active_range[0] < thread or
                                (active_range[0] == thread and active_range[2] <= start)):
            active_range = next(ranges, None)
        label = "unmarked"
        if (active_range and active_range[0] == thread and active_range[1] <= start
                and end <= active_range[2] and active_range[3] in labels):
            label = active_range[3]
        summary[label]["calls"] += 1
        summary[label]["ns"] += end - start
    if not any(label in labels for label in summary):
        raise RuntimeError("No CUDA waits matched NVTX source ranges")
report = [{"site": label, "statement": labels.get(label), **metrics}
          for label, metrics in sorted(summary.items(), key=lambda item: -item[1]["ns"])]
(out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
print(f"{graph_name} returned {expected_pairs} pairs", flush=True)
for row in report[:15]:
    print(row, flush=True)

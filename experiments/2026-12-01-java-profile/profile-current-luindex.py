"""Profile current CFRA CUDA execution with separate host and device measurements."""
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
merge_trace = "--merge-trace" in sys.argv[1:]
graph_name = "avrora" if "--avrora" in sys.argv[1:] else "luindex"
expected_pairs = {"avrora": 21532, "luindex": 9677}[graph_name]
profile_name = "merge-metadata" if merge_trace else "all-filters"
out = data / f"{profile_name}-{graph_name}-profile"
build = root / "build" / ("gpu-mxm-merge-metadata" if merge_trace else "gpu-cfra-all-filters")
library = build / "cuBool/cubool/libcubool.so"
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
hashes = ({str(path.relative_to(root)): runner["sha256"](path) for path in (build / "cfra", library)}
          if merge_trace else
          json.loads((data / "gpu-cfra-all-filters/manifest.json").read_text())["builds"]["integrated"])
runner["verify_hashes"](hashes)
host_only = "--host-only" in sys.argv[1:]
if not host_only:
    out.mkdir()
query = "java_points_to.cnf"
perf = "/usr/lib/linux-tools/5.15.0-202-generic/perf"
env = dict(os.environ, LD_LIBRARY_PATH=str(library.parent))
env.pop("LD_PRELOAD", None)


def run(name, command, run_env=env):
    with (out / f"{name}.stdout").open("wb") as stdout, (out / f"{name}.stderr").open("wb") as stderr:
        subprocess.run(command, env=run_env, stdout=stdout, stderr=stderr, timeout=900, check=True)


with TemporaryDirectory() as work:
    graph, grammars = runner["prepare"](
        data / f"6.0.0/graph/{graph_name}.tar.gz", graph_name, {query}, Path(work))
    inputs = {"graph.txt": runner["sha256"](graph), query: runner["sha256"](grammars[query])}
    expected = json.loads((data / f"airflow-luindex-night/gpu-{graph_name}/manifest.json").read_text())["inputs"]
    if inputs != expected:
        raise ValueError(f"Unexpected {graph_name} inputs")
    solve = [str(build / "cfra"), "--graph", str(graph), "--grammar", str(grammars[query]),
             "--algo", "incremental"]
    prefix = out / "cuda"
    trace = ["nsys", "profile", "--trace=cuda", "--sample=none", "--cpuctxsw=none",
             f"--output={prefix}", *solve]
    counters = [perf, "stat", "-x", ";", "-e",
                "duration_time,cycles,instructions,cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses",
                "--", *solve]
    manifest = {
        "source_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD" if merge_trace else "cbe9721"], text=True).strip(),
        "builds": hashes, "inputs": inputs, "trace": trace, "counters": counters,
    }
    if host_only:
        (out / "host-manifest.json").write_text(json.dumps(manifest, indent=2))
    else:
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        run("cuda", trace)
    answer = rf"^#SEdges: {expected_pairs}$"
    if not re.search(answer, (out / "cuda.stdout").read_text(), re.MULTILINE):
        raise RuntimeError("CUDA trace gave a wrong answer")
    if not host_only:
        run("stats", ["nsys", "stats", "--report=cuda_api_sum,cuda_gpu_kern_sum,cuda_gpu_mem_time_sum,cuda_gpu_mem_size_sum",
                      "--format=csv", str(prefix.with_suffix(".nsys-rep"))])
    if merge_trace or graph_name == "avrora":
        print(f"CUDA trace returned {expected_pairs} pairs", flush=True)
        raise SystemExit(0)
    shim = out / "cubool-timer.so"
    run("shim-build", ["gcc-13", "-std=gnu11", "-O2", "-shared", "-fPIC",
                       "-I", str(root / "src/cfra/cuBool/cubool/include"),
                       str(Path(__file__).with_name("cubool-timer.c")), "-ldl", "-o", str(shim)])
    run("host", counters, dict(env, LD_PRELOAD=str(shim)))
    if not re.search(answer, (out / "host.stdout").read_text(), re.MULTILINE):
        raise RuntimeError("Host timing gave a wrong answer")
print(f"Both profile runs returned {expected_pairs} pairs", flush=True)

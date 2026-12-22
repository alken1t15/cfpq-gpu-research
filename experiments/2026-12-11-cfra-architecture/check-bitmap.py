"""Check coordinates outside timing, or trace the same inputs with Nsight Systems."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "check-gpu-solver-exact.py"))
ROOT, sha, load = S["ROOT"], S["sha"], S["load"]


def references():
    catalog = {x["graph"] for x in load("cpu-solver-five")}
    refs = {x["graph"]: x["reference"]["exports"][0]["sha256"] for x in load("compact-indexed-exact")}
    for file in ("more-pairs-exact", "large-rdf-provenance-exact-geospecies",
                 "large-rdf-provenance-exact-provenance", "large-rdf-provenance-exact-rdf"):
        for x in load(file):
            if x["graph"] not in catalog:
                continue
            if len(set(x["exports"].values())) != 1 or not x["reference_sha256"]:
                raise ValueError(x)
            refs[x["graph"]] = next(iter(x["exports"].values()))
    refs.update({x["graph"]: x["reference_sha256"] for x in load("gpu-original-exact")})
    audit = json.loads((HERE / "large-rdf-provenance-taxonomy-coordinate-audit.json").read_text())
    if audit["cpu"] != audit["gpu"]:
        raise ValueError(audit)
    refs[audit["graph"]] = audit["cpu"]
    return refs


def stats(db):
    current = peak = largest = allocations = 0
    for op, size in db.execute("""
        SELECT lower(coalesce(e.label,e.name)), m.bytes FROM CUDA_GPU_MEMORY_USAGE_EVENTS m
        JOIN ENUM_CUDA_DEV_MEM_EVENT_OPER e ON e.id=m.memoryOperationType
        JOIN ENUM_CUDA_MEM_KIND k ON k.id=m.memKind
        WHERE k.name='CUDA_MEMOPR_MEMORY_KIND_DEVICE' ORDER BY m.start, m.rowid
    """):
        if any(s in op for s in ("free", "dealloc", "release")):
            current -= size
        elif "alloc" in op:
            current += size
            allocations += 1
            largest = max(largest, size)
        if current < 0:
            raise ValueError("Unbalanced memory events")
        peak = max(peak, current)
    if current or not peak:
        raise ValueError("Incomplete memory trace")
    events, ns = Counter(), Counter()
    for name, calls, duration in db.execute("""
        SELECT s.value, count(*), sum(r.end-r.start) FROM CUPTI_ACTIVITY_KIND_RUNTIME r
        JOIN StringIds s ON s.id=r.nameId GROUP BY s.value
    """):
        key = name.split("_v")[0]
        if key.startswith(("cudaMalloc", "cudaFree", "cudaMemcpy")) or "Synchronize" in key:
            events[key] += calls
            ns[key] += duration
    for name, calls, duration in db.execute("""
        SELECT s.value, count(*), sum(k.end-k.start) FROM CUPTI_ACTIVITY_KIND_KERNEL k
        JOIN StringIds s ON s.id=k.demangledName GROUP BY s.value
    """):
        for key in ("DeviceSegmentedRadixSortKernel", "count_bitmap_rows", "fill_bitmap_rows",
                    "count_nz_block_row_large", "count_unique_global_row", "filter_hash_table"):
            if key in name:
                events[key] += calls
                ns[key] += duration
    return dict(peak_device_bytes=peak, largest_device_bytes=largest, allocations=allocations,
                calls=events, durations_ns=ns)


def profile(binary, graph, rules, env, cfg, work, expected):
    work.mkdir(parents=True)
    prefix = work / "cuda"
    cmd = ["nsys", "profile", "--trace=cuda,nvtx", "--sample=none", "--cpuctxsw=none",
           "--cuda-memory-usage=true", "--export=sqlite", f"--output={prefix}", binary,
           "--graph", graph, "--grammar", rules, "--cfg-bench-input", "--algo", "incremental", "--solver-time"]
    # Board-wide sample, including the desktop and profiler. Distinct from logical allocations.
    with (work / "memory.csv").open("w") as stream:
        monitor = subprocess.Popen(["nvidia-smi", "-i", "0", "--query-gpu=memory.used",
                                    "--format=csv,noheader,nounits", "-lms", "100"], stdout=stream)
        try:
            run = subprocess.run(cmd, env=env, cwd=cfg, timeout=900, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True)
        finally:
            monitor.terminate()
            monitor.wait()
    (work / "stdout").write_text(run.stdout)
    run.check_returncode()
    if not re.search(rf"^#SEdges: {expected}$", run.stdout, re.M):
        raise ValueError(work)
    memory = [int(x) for x in (work / "memory.csv").read_text().splitlines() if x.strip().isdigit()]
    with sqlite3.connect(prefix.with_suffix(".sqlite").as_uri() + "?mode=ro", uri=True) as db:
        return dict(samples=len(memory), sampled_board_peak_mib=max(memory), **stats(db))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--diagnostic", type=Path, default=ROOT / "data/flpq-all/gpu-original-exact/diagnostic/cfra")
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--graphs", nargs="+")
    args = parser.parse_args()
    w = args.work.resolve()
    cfg = ROOT / "build/cfg-bench-cfra-gpu"
    refs = references()
    inputs = {x["graph"]: x for x in load("cpu-solver-five")}
    binary = w / "cfra" if args.profile else args.diagnostic.resolve()
    for name in args.graphs or inputs:
        saved = inputs[name]
        with (w / "inputs" / name / "cfg" / name / "case.csv").open() as src:
            (graph, rules, count), = csv.reader(src)
        if (sha(Path(graph)) != saved["cfg_bench_graph"] or sha(Path(rules)) != saved["grammar_sha256"]
                or int(count) != saved["expected"]):
            raise ValueError(name)
        for version in (("new", "base") if args.profile else ("new",)):
            env = dict(os.environ, LD_LIBRARY_PATH=str(w / version), OMP_NUM_THREADS="4", TMPDIR=str(w))
            for key in ("LD_PRELOAD", "CFRA_PAIRS"):
                env.pop(key, None)
            if str(w / version / "libcubool.so") not in subprocess.check_output(["ldd", binary], env=env, text=True):
                raise ValueError("Unexpected cuBool")
            if args.profile:
                result = profile(binary, graph, rules, env, cfg, w / "profiles" / name / version, int(count))
                print(json.dumps(dict(graph=name, version=version, expected=int(count), **result)), flush=True)
            else:
                with TemporaryDirectory(dir=w) as tmp:
                    res = S["export"](binary, graph, rules, env, cfg, Path(tmp), refs[name], int(count))
                    print(json.dumps(dict(graph=name, expected=int(count), reference_sha256=refs[name], **res)),
                          flush=True)
                    if res["status"] != "exact":
                        raise ValueError(name)


if __name__ == "__main__":
    main()

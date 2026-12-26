"""Profile the same verified FLPQ/CFG_bench input outside the timing series."""
import os
from pathlib import Path
import subprocess
import sys
import sqlite3
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import flpq_bench as bench
import flpq_runtime as rt


def extract(work):
    db = sqlite3.connect(f"file:{work}/trace.sqlite?mode=ro", uri=True)
    stats = {}
    api = dict(db.execute("""select value,count(*) from CUPTI_ACTIVITY_KIND_RUNTIME r
                             join StringIds s on r.nameId=s.id group by value"""))
    for op in ("cudaMalloc", "cudaFree", "cudaStreamSynchronize", "cudaDeviceSynchronize",
               "cudaMemcpy", "cudaMemcpyAsync", "cudaLaunchKernel"):
        stats[op] = sum(v for name, v in api.items() if name.split("_v")[0] == op)
    for k, count, size in db.execute("""select copyKind,count(*),sum(bytes)
                                      from CUPTI_ACTIVITY_KIND_MEMCPY group by copyKind"""):
        kind = {1: "H2D", 2: "D2H", 8: "D2D"}.get(k, str(k))
        stats[kind] = dict(count=count, bytes=size)
    active = peak = 0
    for op, size in db.execute("""select memoryOperationType,bytes from CUDA_GPU_MEMORY_USAGE_EVENTS
                                 where memKind=2 order by start, rowid"""):
        active += size if op == 0 else -size
        peak = max(active, peak)
    stats["device_alloc_peak_bytes"] = peak
    stats["device_alloc_final_bytes"] = active
    for name in ("gather", "pack", "store"):
        stats[name] = db.execute("""select count(*) from CUPTI_ACTIVITY_KIND_KERNEL k
                                 join StringIds s on k.demangledName=s.id
                                 where value like ?""", (f"%row_union::{name}(%",)).fetchone()[0]
    db.close()
    print(json.dumps(stats, indent=2))


def capture(build, work):
    work.mkdir(parents=True)
    case, = rt.select(["xz_field_sensitive_alias"])
    tasks = bench.plan([case], "gpu", "original", "match")
    cfg = bench.inputs(case, tasks, rt.CFG, work)["original"]
    graph, grammar, count = cfg.read_text().strip().split(",")
    env = dict(os.environ, LD_LIBRARY_PATH=str(build / "cuBool/cubool"), CFRA_OPTION_STATS="1")
    cmd = [str(build / "cfra"), "--algo", "incremental", "--solver-time", "--cfg-bench-input",
           "--graph", graph, "--grammar", grammar, "--gpu-options", "all,format,lazy,block"]
    run = subprocess.run(["nsys", "profile", "-t", "cuda", "--sample=none", "--cpuctxsw=none",
                          "--cuda-memory-usage=true", "--export=sqlite", "-o", str(work / "trace"), *cmd],
                         env=env, check=True, text=True, stdout=subprocess.PIPE)
    bench.require(f"#SEdges: {count}" in run.stdout.splitlines(), "Unexpected result")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: trace.py TRACE_DIRECTORY [GPU_BUILD_TO_PROFILE]")
    work = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 3:
        capture(Path(sys.argv[2]).resolve(), work)
    extract(work)

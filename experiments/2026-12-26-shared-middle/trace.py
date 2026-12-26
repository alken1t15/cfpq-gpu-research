"""Count full-process CUDA events outside the paired timing runs."""
import argparse
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from bench import b, rt, OPTIONS, HERE

extract = runpy.run_path(str(HERE.parent / "2026-12-26-device-products/trace.py"))["extract"]


def capture(build, cfg, directory, option, n):
    graph, cnf, pairs = cfg.read_text().strip().split(",")
    env = dict(os.environ, LD_LIBRARY_PATH=str(build / rt.LIBRARY.parent), CFRA_OPTION_STATS="1",
               OMP_NUM_THREADS="4", OMP_DYNAMIC="FALSE")
    directory.mkdir(parents=True)
    cmd = ["nsys", "profile", "-t", "cuda", "--sample=none", "--cpuctxsw=none",
           "--cuda-memory-usage=true", "--export=sqlite", "-o", str(directory / "trace"),
           str(build / "cfra"), "--algo", "incremental", "--solver-time", "--cfg-bench-input",
           "--graph", graph, "--grammar", cnf, "--gpu-options", option]
    proc = subprocess.run(cmd, env=env, text=True, capture_output=True)
    (directory / "profile.log").write_text(proc.stdout + "\n" + proc.stderr)
    b.require(proc.returncode == 0 and f"#SEdges: {pairs}" in proc.stdout.splitlines(), directory)
    with contextlib.redirect_stdout(io.StringIO()) as f:
        extract(directory)
    stats = json.loads(f.getvalue())
    db = sqlite3.connect(f"file:{directory}/trace.sqlite?mode=ro", uri=True)
    stats["largest_device_allocation"], stats["row_size_allocations"] = db.execute(
        """select max(bytes), sum(bytes=?) from CUDA_GPU_MEMORY_USAGE_EVENTS
           where memKind=2 and memoryOperationType=0""", (4*(n+1),)).fetchone()
    stats["kernels"], stats["kernel_ns"] = db.execute(
        "select count(*),sum(end-start) from CUPTI_ACTIVITY_KIND_KERNEL").fetchone()
    db.close()
    b.require(stats["device_alloc_final_bytes"] == 0, stats)
    return dict(stats, options=option, pairs=int(pairs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--java", type=Path, required=True)
    args = parser.parse_args()
    build = args.gpu_build.resolve()
    out = args.out.resolve()
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        manifest = json.loads((args.java / "manifest.json").read_text())
        for p in (build / "cfra", build / rt.LIBRARY):
            b.require(rt.sha(p) == manifest["sha256"][p.name], p)
        out.mkdir(parents=True)
        for case in rt.select(["luindex", "tradebeans"]):
            t, = b.plan([case], "gpu", "rewritten", "match")
            i = manifest["tasks"].index(t)
            record = json.loads((args.java / f"task-{i:02d}.json").read_text())
            with TemporaryDirectory(dir=out) as temp:
                cfg = b.inputs(case, [t], rt.CFG, Path(temp))["rewritten"]
                for key, option in OPTIONS.items():
                    if record["checks"][key]["status"] != "exact":
                        continue
                    name = t["graph"] + "-" + key
                    data = capture(build, cfg, out / name, option, t["vertices"])
                    b.write_json(out / (name + ".json"), data)
                    print(name, data["device_alloc_peak_bytes"], data["kernels"], flush=True)

"""Separate full-process Nsight captures on previously verified inputs."""
import argparse
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "2026-12-26-device-products"
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import flpq_bench as bench
import flpq_runtime as rt

extract = runpy.run_path(str(OLD / "trace.py"))["extract"]
OPTIONS = {"standard": "all", "block": "all,block", "lazy": "all,lazy"}


def profile(build, cfg, dest, key, expected):
    graph, cnf, count = cfg.read_text().strip().split(",")
    bench.require(int(count) == expected, graph)
    dest.mkdir(parents=True)
    env = dict(os.environ, LD_LIBRARY_PATH=str(build / rt.LIBRARY.parent), CFRA_OPTION_STATS="1",
               OMP_NUM_THREADS="4", OMP_DYNAMIC="FALSE")
    cmd = ["nsys", "profile", "-t", "cuda", "--sample=none", "--cpuctxsw=none",
           "--cuda-memory-usage=true", "--export=sqlite", "-o", str(dest / "trace"),
           str(build / "cfra"), "--algo", "incremental", "--solver-time", "--cfg-bench-input",
           "--graph", graph, "--grammar", cnf, "--gpu-options", OPTIONS[key]]
    proc = subprocess.run(cmd, env=env, text=True, capture_output=True)
    logs = proc.stdout + "\n" + proc.stderr
    (dest / "profile.log").write_text(logs)
    bench.require(proc.returncode == 0 and f"#SEdges: {expected}" in logs.splitlines(), str(dest))
    with contextlib.redirect_stdout(io.StringIO()) as capture:
        extract(dest)
    stats = json.loads(capture.getvalue())
    for name in ("OptionStats", "DeltaTransfers", "RowFallbacks"):
        values, = re.findall(rf"^{name}: ([0-9 ]+)$", logs, re.M)
        stats[name] = list(map(int, values.split()))
    db = sqlite3.connect(f"file:{dest}/trace.sqlite?mode=ro", uri=True)
    kernels = list(db.execute("""select value,count(*),sum(end-start)
                              from CUPTI_ACTIVITY_KIND_KERNEL k join StringIds s
                              on k.demangledName=s.id group by value"""))
    db.close()
    for name, prefix in {"classify": "void nsparse::util::detail::kernel_call_impl<void nsparse::count_nz_functor_t",
                         "pack_kernel": "cubool::row_union::pack(",
                         "merge_count": "void nsparse::merge_path_count<",
                         "all_kernels": ""}.items():
        selected = [(n, ns) for desc, n, ns in kernels if desc.startswith(prefix)
                    or desc.startswith("void " + prefix)]
        stats[name] = {"calls": sum(n for n, _ in selected), "ns": sum(ns for _, ns in selected)}
    bench.require(stats["device_alloc_final_bytes"] == 0 and stats["pack"] == stats["OptionStats"][2],
                  f"Check capture {dest}")
    stats["pairs"] = expected
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build = args.gpu_build.resolve()
    out = args.out.resolve()
    base = OLD / "csr"
    manifest = json.loads((base / "manifest.json").read_text())
    checks = json.loads((base / "checks.json").read_text())
    hashes = manifest["sha256"]["standard"]
    cases = rt.select(["atom", "xz_field_sensitive_alias", "luindex"])
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        bench.require(rt.sha(build / "cfra") == hashes["cfra"] and
                      rt.sha(build / rt.LIBRARY) == hashes["libcubool.so"], "Different build")
        out.mkdir(parents=True)
        for case in cases:
            task, = bench.plan([case], "gpu", "original", "match")
            graph = task["graph"]
            bench.require(task in manifest["tasks"], graph)
            with TemporaryDirectory(dir=out) as temp:
                cfg = bench.inputs(case, [task], rt.CFG, Path(temp))["original"]
                for key in OPTIONS:
                    proof = checks[f"{graph}/original/{key}"]
                    bench.require(proof["status"] == "exact" and proof["pairs_sha256"] == task["pairs_sha256"], key)
                    stats = profile(build, cfg, out / graph / key, key, task["expected"])
                    bench.write_json(out / f"{graph}-{key}.json", stats)
                    print(graph, key, stats["cudaLaunchKernel"], stats["pack"], stats["classify"], flush=True)


if __name__ == "__main__":
    main()

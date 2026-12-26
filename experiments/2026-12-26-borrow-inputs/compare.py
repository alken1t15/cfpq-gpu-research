"""Validate read-only input deltas on matched CFG_bench tasks."""
import argparse
import csv
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
from statistics import mean, stdev
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import flpq_bench as bench
import flpq_runtime as rt

run_task = runpy.run_path(str(HERE.parent / "2026-12-26-block-catalog/run.py"))["run_task"]
OPTIONS = {"standard": "all", "borrow": "all,borrow"}


def capture(args):
    build = args.gpu_build.resolve()
    out = args.out.resolve()
    variants = {k: argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
                gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=300,
                verify_pairs=True, vram=False, out=out / k) for k, flags in OPTIONS.items()}
    os.environ["CFRA_OPTION_STATS"] = "1"
    cases = rt.select(args.graph)
    tasks = bench.plan(cases, "gpu", args.grammar, "match")
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hashes = bench.binaries(variants["borrow"], ["gpu"])["gpu"]
        reference = json.loads((HERE.parent / "2026-12-26-device-products/csr/manifest.json").read_text())
        for key in ("cfg_bench", "libcubool.so"):
            bench.require(hashes[key] == reference["sha256"]["standard"][key], key)
        out.mkdir(parents=True)
        for v in variants.values():
            v.out.mkdir()
        bench.write_json(out / "manifest.json", dict(tasks=tasks, options=OPTIONS, sha256=hashes,
                         hardware=bench.hardware(["gpu"]), repeats=5, threads=4, warmup=0, timeout=300))
        with (out / "results.jsonl").open("x") as raw:
            for i, t in enumerate(tasks):
                case = next(c for c in cases if c["graph"] == t["graph"])
                rt.prepare([case])
                with TemporaryDirectory(dir=out) as temp:
                    config = bench.inputs(case, [t], rt.CFG, Path(temp))[t["mode"]]
                    dest = out / f"task-{i:02d}.json"
                    run_task(t, i, variants, config, dest)
                item = json.loads(dest.read_text())
                for key, check in item["checks"].items():
                    folder = out / key / t["graph"] / t["mode"] / "pairs-gpu"
                    log = (folder / "stderr").read_text(errors="replace")
                    if check["status"] == "exact" and key == "borrow":
                        match, = re.findall(r"^BorrowedLabels: (\d+)$", log, re.M)
                        check["labels"] = int(match)
                    if check["status"] != "exact":
                        check["error"] = re.findall(r"cuBool error \d+ at [^\n]*/(\w+\.cpp:\d+)", log)
                raw.write(json.dumps(item) + "\n")
                raw.flush()
        bench.require(bench.binaries(variants["borrow"], ["gpu"])["gpu"] == hashes, "Binary changed")


def summarize(folder):
    meta = json.loads((folder / "manifest.json").read_text())
    items = [json.loads(line) for line in (folder / "results.jsonl").read_text().splitlines()]
    bench.require(meta["options"] == OPTIONS and len(items) == len(meta["tasks"]), "Incomplete series")
    with (folder / "summary.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["graph", "mode", "standard_check", "borrow_check", "labels", "standard_device_mib",
                         "borrow_device_mib", "standard_s", "borrow_s", "change_pct", "wins", "sd_delta_s"])
        for i, (t, item) in enumerate(zip(meta["tasks"], items)):
            checks, runs = item["checks"], item["runs"]
            tag = [t["graph"], t["mode"]]
            bench.require(tag == [item["graph"], item["mode"]], tag)
            for proof in checks.values():
                if proof["status"] == "exact":
                    bench.require(proof["pairs_sha256"] == t["pairs_sha256"] and proof["device_samples"] > 0, tag)
            statuses = [checks[k]["status"] for k in OPTIONS]
            peaks = [checks[k]["device_peak_bytes"] for k in OPTIONS]
            row = tag + statuses + [checks["borrow"].get("labels")] + [p / 2**20 if p else None for p in peaks]
            if statuses == ["exact", "exact"]:
                bench.require(len(runs) == 10, tag)
                for j, r in enumerate(runs):
                    bench.require(r["status"] == "ok" and r["pairs"] == t["expected"] and
                                  (r["repeat"], r["position"]) == (j // 2 + 1, j % 2 + 1)
                                  and r["variant"] == list(OPTIONS)[(i + j // 2 + j % 2) % 2]
                                  and all(r[k] == t[k] for k in ("graph", "mode", "graph_sha256", "grammar_sha256")), tag)
                a, b = [[r["solver_seconds"] for r in runs if r["variant"] == k] for k in OPTIONS]
                delta = [y - x for x, y in zip(a, b)]
                row.extend([mean(a), mean(b), 100 * mean(delta) / mean(a), sum(d < 0 for d in delta), stdev(delta)])
            else:
                bench.require(not runs, tag)
                row.extend([None] * 5)
            writer.writerow(row)
            print(*row[:10])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graph", action="append", default=[])
    parser.add_argument("--grammar", choices=("both", "original", "rewritten"), default="both")
    args = parser.parse_args()
    if args.gpu_build:
        capture(args)
    summarize(args.out)

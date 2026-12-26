"""Paired cold runs. If a baseline export fails, time only verified modes."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import flpq_bench as b
import flpq_runtime as rt

OPTIONS = {"standard": "all", "middle": "all,middle"}


def tasks_for(suite):
    if suite == "java":
        cases = [c for c in rt.select([]) if c["grammar"] == "java_points_to.cnf"]
        tasks = b.plan(cases, "gpu", "rewritten", "match")
        prior = json.loads((HERE.parent / "2026-12-26-block-catalog/data/manifest.json").read_text())
        b.require(all(t in prior["tasks"] for t in tasks), "Not the same catalog")
        # Cover the three prior failures first. This order affects scheduling only.
        failed = {v["graph"] for line in (HERE.parent / "2026-12-26-block-catalog/data/results.jsonl")
                  .read_text().splitlines() if (v := json.loads(line))["checks"]["standard"]["status"] != "exact"}
        tasks.sort(key=lambda t: (t["graph"] not in failed, t["vertices"]))
    else:
        cases = rt.select(["unigraph_1", "xz", "airflow", "xz_field_sensitive_alias",
                           "luindex", "jiaozi", "atom", "bzip"])
        tasks = b.plan(cases, "gpu", "original", "match")
    return cases, tasks


def counters(folder, key, status):
    log = (folder / "stderr").read_text(errors="replace")
    if status not in ("ok", "exact"):
        return {"error": re.findall(r"cuBool error \d+ at [^\n]*/(\w+\.cpp:\d+)", log)}
    if key == "standard":
        b.require("SharedMiddle:" not in log, folder)
        return {}
    values, = re.findall(r"^SharedMiddle: (\d+) (\d+) (\d+)$", log, re.M)
    return dict(zip(("folded", "inputs", "probes"), map(int, values)))


def execute(task, index, config, variants):
    graph, mode = task["graph"], task["mode"]
    checks, runs = {}, []
    keys = list(variants)
    if index % 2:
        keys.reverse()
    for key in keys:
        v = variants[key]
        sample = argparse.Namespace(**vars(v))
        sample.vram = True
        status = b.verify(sample, task, "gpu", config, None)
        folder = v.out / graph / mode / "pairs-gpu"
        proof = json.loads((folder / "verification.json").read_text())
        parsed = b.result(proof, folder, task["expected"])
        if status == "exact":
            b.require(parsed["status"] == "ok" and parsed["device_samples"], folder)
        checks[key] = dict(proof, device_peak_bytes=parsed["device_peak_bytes"],
                           device_samples=parsed["device_samples"], **counters(folder, key, status))
        print(key, status, checks[key].get("folded"), checks[key].get("inputs"), flush=True)
    keys = [k for k in keys if checks[k]["status"] == "exact"]
    for i in range(1, 6):
        for pos, key in enumerate(keys, 1):
            v = variants[key]
            row = b.measure(v, task, "gpu", i, pos, config)
            folder = v.out / graph / mode / f"{i}-gpu"
            runs.append(dict(row, variant=key, **counters(folder, key, row["status"])))
        keys.reverse()
        if any(r["status"] != "ok" for r in runs):
            break
    return dict(graph=graph, mode=mode, checks=checks, runs=runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--suite", choices=["java", "controls"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    build, out = args.gpu_build.resolve(), args.out.resolve()
    cases, tasks = tasks_for(args.suite)
    os.environ["CFRA_OPTION_STATS"] = "1"
    variants = {k: argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
                gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=300,
                verify_pairs=True, vram=False, out=out / k) for k, flags in OPTIONS.items()}
    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hashes = b.binaries(variants["middle"], ["gpu"])["gpu"]
        baseline = json.loads((HERE.parent / "2026-12-26-borrow-inputs/memory/manifest.json").read_text())
        for key in ("cfg_bench", "libcubool.so"):
            b.require(hashes[key] == baseline["sha256"][key], key)
        meta = dict(tasks=tasks, options=OPTIONS, sha256=hashes, hardware=b.hardware(["gpu"]), repeats=5,
                    threads=4, timeout=300, warmup=0, runner=rt.sha(Path(__file__)))
        if args.resume:
            b.require(meta == json.loads((out / "manifest.json").read_text()), "Manifest mismatch")
        else:
            out.mkdir(parents=True)
            b.write_json(out / "manifest.json", meta)
        for v in variants.values():
            v.out.mkdir(exist_ok=True)
        for i, t in enumerate(tasks):
            case = next(c for c in cases if c["graph"] == t["graph"])
            rt.prepare([case])
            with TemporaryDirectory(dir=out) as temp:
                cfg = b.inputs(case, [t], rt.CFG, Path(temp))[t["mode"]]
                item = execute(t, i, cfg, variants)
            b.write_json(out / f"task-{i:02d}.json", item)
        b.require(b.binaries(variants["middle"], ["gpu"])["gpu"] == hashes, "Build changed")


if __name__ == "__main__":
    main()

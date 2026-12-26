"""Paired all versus all,block through CFG_bench, with independent exact exports."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import flpq_bench as bench
import flpq_runtime as rt

OPTIONS = {"standard": "all", "block": "all,block"}


def read(path):
    return json.loads(path.read_text())


def run_task(task, index, variants, config, dest):
    checks, timings = {}, []
    keys = list(variants)
    if index % 2:
        keys.reverse()
    for key in keys:
        args = variants[key]
        folder = args.out / task["graph"] / task["mode"] / "pairs-gpu"
        sample = argparse.Namespace(**vars(args))
        sample.vram = True
        status = bench.verify(sample, task, "gpu", config, None)
        proof = read(folder / "verification.json")
        parsed = bench.result(proof, folder, task["expected"])
        if status == "exact":
            bench.require(parsed["status"] == "ok" and parsed["device_samples"], str(folder))
        checks[key] = dict(proof, device_peak_bytes=parsed["device_peak_bytes"],
                           device_samples=parsed["device_samples"])
    if all(c["status"] == "exact" for c in checks.values()):
        for i in range(1, bench.REPEATS + 1):
            for position, key in enumerate(keys, 1):
                args = variants[key]
                row = bench.measure(args, task, "gpu", i, position, config)
                folder = args.out / task["graph"] / task["mode"] / f"{i}-gpu"
                log = (folder / "stderr").read_text(errors="replace")
                stats = re.findall(r"^OptionStats: (\d+) (\d+) (\d+) (\d+)$", log, re.M)
                counters = list(map(int, stats[0])) if len(stats) == 1 else None
                if row["status"] == "ok":
                    bench.require(counters is not None, f"Missing counters in {folder}")
                timings.append(dict(row, variant=key, counters=counters))
            keys.reverse()
            if any(r["status"] != "ok" for r in timings):
                break
    bench.write_json(dest, dict(graph=task["graph"], mode=task["mode"], checks=checks, runs=timings))
    print("finished", index + 1, task["graph"], task["mode"], len(timings), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graph", action="append", default=[])
    parser.add_argument("--grammar", choices=("both", "original", "rewritten"), default="both")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    build = args.gpu_build.resolve()
    out = args.out.resolve()
    os.environ["CFRA_OPTION_STATS"] = "1"
    variants = {k: argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
                gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=args.timeout,
                verify_pairs=True, vram=False, out=out / k) for k, flags in OPTIONS.items()}
    cases = rt.select(args.graph)
    tasks = bench.plan(cases, "gpu", args.grammar, "match")
    tasks.sort(key=lambda t: (t["mode"], t["vertices"]))
    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hashes = bench.binaries(variants["block"], ["gpu"])["gpu"]
        manifest = dict(tasks=tasks, options=OPTIONS, sha256=hashes, hardware=bench.hardware(["gpu"]),
                        threads=4, repeats=bench.REPEATS, warmup=0, timeout=args.timeout,
                        vram="verification only", runner=rt.sha(Path(__file__)))
        if args.resume:
            bench.require(read(out / "manifest.json") == manifest, "Different binary, inputs or run settings")
        else:
            out.mkdir(parents=True)
            bench.write_json(out / "manifest.json", manifest)
        for variant in variants.values():
            variant.out.mkdir(exist_ok=True)
        for i, task in enumerate(tasks):
            dest = out / f"task-{i:02d}.json"
            case = next(c for c in cases if c["graph"] == task["graph"])
            rt.prepare([case])
            with TemporaryDirectory(dir=out) as temp:
                config = bench.inputs(case, [task], rt.CFG, Path(temp))[task["mode"]]
                run_task(task, i, variants, config, dest)
        bench.require(bench.binaries(variants["block"], ["gpu"])["gpu"] == hashes, "Binary changed")


if __name__ == "__main__":
    main()

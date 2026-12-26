"""Paired, fresh-process test of the block option versus the standard GPU plan."""
import argparse
import csv
import fcntl
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import flpq_bench as bench
import flpq_runtime as rt

compare = runpy.run_path(str(ROOT / "scripts/compare-gpu-flags.py"))["compare"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graph", action="append", required=True)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.native = True
    build = args.gpu_build.resolve()
    cases = rt.select(args.graph)
    options = dict(block="all,block", standard="all")
    variants = {k: argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
                gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=300,
                verify_pairs=True, vram=False, out=args.out) for k, flags in options.items()}
    tasks = bench.plan(cases, "gpu", "original", "match")
    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rt.prepare(cases)
        hashes = bench.binaries(variants["standard"], ["gpu"])
        args.out.mkdir(parents=True)
        bench.write_json(args.out / "manifest.json", dict(tasks=tasks, options=options, sha256=hashes,
                         hardware=bench.hardware(["gpu"]), repeats=5, threads=4, warmup=0, timeout=300))
        with (args.out / "results.jsonl").open("x") as raw, (args.out / "summary.csv").open("x") as table:
            writer = csv.writer(table, lineterminator="\n")
            writer.writerow(["graph", "mode", "variant", "s1", "s2", "s3", "s4", "s5", "mean_s", "sd_s"])
            for case in cases:
                task, = [t for t in tasks if t["graph"] == case["graph"]]
                with TemporaryDirectory(dir=args.out) as temp:
                    config = bench.inputs(case, [task], rt.CFG, Path(temp))["original"]
                    writer.writerows(compare(args, task, config, variants, raw))
                    table.flush()


if __name__ == "__main__":
    main()

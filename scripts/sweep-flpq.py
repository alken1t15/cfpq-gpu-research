"""Evaluate all incremental feature subsets, sharing one CUDA context per graph/CNF."""
import argparse
import csv
import random
from pathlib import Path
import statistics
from tempfile import TemporaryDirectory
import fcntl

import flpq_runtime as rt
import flpq_bench as bench

FLAGS = "empty batch prefix share factor compact delta reuse project support witness disjoint".split()
FULL = (1 << len(FLAGS)) - 1


def summarize(folder):
    samples = {}
    for line in (folder / "stdout").read_text().splitlines():
        if line.startswith("Trial: "):
            repeat, mask, seconds = line[7:].split(",")
            key = int(mask), int(repeat)
            bench.require(key not in samples and float(seconds) > 0, line)
            samples[key] = float(seconds)
    bench.require(len(samples) == 5 * (FULL + 1), "Incomplete sweep")
    means = {}
    with (folder / "times.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["mask", "s1", "s2", "s3", "s4", "s5", "mean_s", "sd_s"])
        for mask in range(FULL + 1):
            values = [samples[mask, i] for i in range(1, 6)]
            means[mask] = statistics.mean(values)
            writer.writerow([mask, *values, means[mask], statistics.stdev(values)])
    with (folder / "effects.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["flag", "alone_s", "without_s", "saving_in_full_pct", "mean_paired_saving_ms"])
        for i, flag in enumerate(FLAGS):
            bit = 1 << i
            diff = [t - means[m | bit] for m, t in means.items() if not m & bit]
            without = means[FULL ^ bit]
            writer.writerow([flag, means[bit], without, 100 * (1 - means[FULL] / without),
                             1000 * statistics.mean(diff)])
    print(folder, "none", means[0], "all", means[FULL], "minimum mask", min(means, key=means.get), flush=True)


def contrast(args, task, config, folder):
    """Cold processes for the full model, plain solver and leave-one-out cases."""
    masks = list(args.masks) if args.masks else [0, FULL] + [FULL ^ (1 << i) for i in range(len(FLAGS))]
    rng = random.Random(4711)
    records = {m: [] for m in masks}
    folder.mkdir(parents=True)
    for repeat in range(1, 6):
        rng.shuffle(masks)
        for mask in masks:
            args.gpu_options = ",".join(f for i, f in enumerate(FLAGS) if mask & (1 << i)) or "none"
            path = folder / f"{repeat}-{mask}"
            record = bench.run_adapter(args, "gpu", config, path)
            record.update(bench.result(record, path, task["expected"]))
            bench.write_json(path / "record.json", record)
            bench.require(record["status"] == "ok", f"Failed contrast: {path}")
            records[mask].append(record["solver_seconds"])
        print(task["graph"], task["mode"], repeat, flush=True)
    with (folder / "times.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["mask", "s1", "s2", "s3", "s4", "s5", "mean_s", "sd_s"])
        for mask, times in records.items():
            args.gpu_options = ",".join(f for i, f in enumerate(FLAGS) if mask & (1 << i)) or "none"
            check = dict(task, mode=task["mode"] + "-" + str(mask))
            bench.require(bench.verify(args, check, "gpu", config, None) == "exact", f"Mask {mask}")
            writer.writerow([mask, *times, statistics.mean(times), statistics.stdev(times)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", action="append", required=True)
    parser.add_argument("--grammar", choices=["original", "rewritten", "both"], default="both")
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--contrast", action="store_true", help="Fresh processes, disable one flag at a time")
    parser.add_argument("--masks", nargs="+", type=int, help="Compare selected masks in fresh processes")
    parser.add_argument("--timeout", type=int, default=7200)
    args = parser.parse_args()
    if args.masks:
        if len(set(args.masks)) != len(args.masks) or any(m < 0 or m > FULL for m in args.masks):
            parser.error(f"Use distinct masks between 0 and {FULL}")
        args.contrast = True
    args.out = args.out.resolve()
    args.gpu_build = args.gpu_build.resolve()
    args.gpu_export = args.gpu_build / "cfra-pairs"
    args.threads, args.gpu_cfg, args.lib = 4, rt.CFG, rt.LIB
    args.verify_pairs, args.gpu_options, args.vram = True, "all", False
    cases = rt.select(args.graph)
    tasks = bench.plan(cases, "gpu", args.grammar, "match")
    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rt.prepare(cases)
        binaries = bench.binaries(args, ["gpu"])
        args.out.mkdir(parents=True)
        bench.write_json(args.out / "manifest.json", dict(tasks=tasks, flags=FLAGS, seed=4711,
                         contrast=args.contrast, masks=args.masks, timeout=args.timeout, sha256=binaries, hardware=bench.hardware(["gpu"])))
        for case in cases:
            group = [t for t in tasks if t["graph"] == case["graph"]]
            with TemporaryDirectory(dir=args.out) as temp:
                configs = bench.inputs(case, group, rt.CFG, Path(temp))
                for task in group:
                    config = configs[task["mode"]]
                    if args.contrast:
                        contrast(args, task, config, args.out / task["graph"] / task["mode"] / "contrast")
                        continue
                    args.gpu_options = "all"
                    bench.require(bench.verify(args, task, "gpu", config, None) == "exact", "Reference mismatch")
                    args.gpu_options = "sweep"
                    folder = args.out / task["graph"] / task["mode"] / "grid"
                    record = bench.run_adapter(args, "gpu", config, folder)
                    record.update(bench.result(record, folder, task["expected"]))
                    bench.write_json(folder / "record.json", record)
                    bench.require(record["status"] == "ok", f"Failed sweep: {folder}")
                    summarize(folder)


if __name__ == "__main__":
    main()

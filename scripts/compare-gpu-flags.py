"""Paired cold-process measurements of GPU analogues of FastMatrix flags."""
import argparse
import csv
import fcntl
import json
from pathlib import Path
import re
import statistics
from tempfile import TemporaryDirectory

import flpq_bench as bench
import flpq_runtime as rt


def compare(args, task, config, variants, out):
    runs = {key: [] for key in variants}
    for key, variant in variants.items():
        check = dict(task, mode=task["mode"] + "-" + key)
        bench.require(bench.verify(variant, check, "gpu", config, None) == "exact", key)
    for i in range(5):
        order = list(variants)
        # Reverse each adjacent pair of rounds, rotating the starting point.
        shift = i // 2
        order = order[shift:] + order[:shift]
        if i % 2:
            order.reverse()
        for position, key in enumerate(order, 1):
            variant = variants[key]
            folder = args.out / task["graph"] / task["mode"] / f"{i+1}-{key}"
            env = bench.environment(variant, "gpu")
            env["CFRA_OPTION_STATS"] = "1"
            record = bench.run_adapter(variant, "gpu", config, folder, env)
            record.update(bench.result(record, folder, task["expected"]))
            stats = re.search(r"^OptionStats: (\d+) (\d+) (\d+) (\d+)$",
                              (folder / "stderr").read_text(), re.M)
            bench.require(stats or key == "reference", f"No counters: {folder}")
            record.update(graph=task["graph"], mode=task["mode"], variant=key, repeat=i+1,
                          position=position, exact=True, counters=list(map(int, stats.groups())) if stats else None)
            bench.write_json(folder / "record.json", record)
            bench.require(record["status"] == "ok", str(folder))
            out.write(json.dumps(record) + "\n")
            out.flush()
            runs[key].append(record["solver_seconds"])
        print(task["graph"], task["mode"], i+1, flush=True)
    return [[task["graph"], task["mode"], key, *times, statistics.mean(times), statistics.stdev(times)]
            for key, times in runs.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--graph", action="append", required=True)
    parser.add_argument("--grammar", choices=("original", "rewritten", "both"), default="original")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    args.out = args.out.resolve()
    cases = rt.select(args.graph)
    tasks = bench.plan(cases, "gpu", args.grammar, "match")
    options = dict(reference="all", standard="all", format="all,format", lazy="all,lazy",
                   block="all,block", combined="all,format,lazy,block")
    variants = {}
    for key, flags in options.items():
        build = (args.reference if key == "reference" else args.gpu_build).resolve()
        variants[key] = argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
            gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=args.timeout,
            verify_pairs=True, vram=False, out=args.out)
    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rt.prepare(cases)
        hashes = {k: bench.binaries(variants[k], ["gpu"])["gpu"] for k in ("reference", "standard")}
        bench.require(hashes["reference"]["libcubool.so"] == hashes["standard"]["libcubool.so"],
                      "Use the same cuBool build")
        args.out.mkdir(parents=True)
        bench.write_json(args.out / "manifest.json", dict(tasks=tasks, options=options, sha256=hashes,
                         hardware=bench.hardware(["gpu"]), repeats=5, threads=4, warmup=0, timeout=args.timeout))
        with (args.out / "results.jsonl").open("x") as out, (args.out / "summary.csv").open("x") as summary:
            writer = csv.writer(summary, lineterminator="\n")
            writer.writerow(["graph", "mode", "variant", "s1", "s2", "s3", "s4", "s5", "mean_s", "sd_s"])
            for case in cases:
                group = [t for t in tasks if t["graph"] == case["graph"]]
                with TemporaryDirectory(dir=args.out) as temp:
                    configs = bench.inputs(case, group, rt.CFG, Path(temp))
                    for task in group:
                        writer.writerows(compare(args, task, configs[task["mode"]], variants, out))
                        summary.flush()


if __name__ == "__main__":
    main()

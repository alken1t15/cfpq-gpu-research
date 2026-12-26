"""Repeat all cases with mean solver time at least 5% above standard."""
import argparse
import csv
import fcntl
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from bench import b, rt, execute, HERE, OPTIONS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build, out = args.gpu_build.resolve(), args.out.resolve()
    variants = {k: argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
                gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=300,
                verify_pairs=True, vram=False, out=out / k) for k, flags in OPTIONS.items()}
    tasks = []
    os.environ["CFRA_OPTION_STATS"] = "1"
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hashes = b.binaries(variants["middle"], ["gpu"])["gpu"]
        for suite in ("controls", "remaining", "java"):
            meta = json.loads((HERE / suite / "manifest.json").read_text())
            b.require(meta["sha256"] == hashes and meta["hardware"] == b.hardware(["gpu"]), suite)
            with (HERE / suite / "summary.csv").open(newline="") as src:
                for t, row in zip(meta["tasks"], csv.DictReader(src), strict=True):
                    b.require((t["graph"], t["mode"]) == (row["graph"], row["mode"]), row)
                    if float(row["change_pct"] or 0) >= 5:
                        tasks.append(t)
        if not tasks:
            return
        out.mkdir(parents=True)
        for v in variants.values():
            v.out.mkdir(exist_ok=True)
        meta.update(tasks=tasks, repeat_driver=rt.sha(Path(__file__)))
        b.write_json(out / "manifest.json", meta)
        for i, t in enumerate(tasks):
            case, = rt.select([t["graph"]])
            rt.prepare([case])
            with TemporaryDirectory(dir=out) as temp:
                cfg = b.inputs(case, [t], rt.CFG, Path(temp))[t["mode"]]
                item = execute(t, i, cfg, variants)
            b.write_json(out / f"task-{i:02d}.json", item)
        b.require(b.binaries(variants["middle"], ["gpu"])["gpu"] == hashes, "Build changed")


if __name__ == "__main__":
    main()

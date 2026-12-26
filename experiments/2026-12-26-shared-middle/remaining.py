"""Complete the 50-input catalog, excluding inputs covered by the first two runs."""
from pathlib import Path
import argparse
import fcntl
import json
import os
from tempfile import TemporaryDirectory
from bench import b, rt, tasks_for, execute, OPTIONS


def remaining():
    covered = {(t["graph"], t["mode"]) for suite in ("java", "controls") for t in tasks_for(suite)[1]}
    cases = rt.select([])
    tasks = b.plan(cases, "gpu", "both", "match")
    return cases, [t for t in tasks if (t["graph"], t["mode"]) not in covered]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    build, out = args.gpu_build.resolve(), args.out.resolve()
    cases, tasks = remaining()
    os.environ["CFRA_OPTION_STATS"] = "1"
    variants = {k: argparse.Namespace(gpu_build=build, gpu_export=build / "cfra-pairs",
                gpu_options=flags, threads=4, gpu_cfg=rt.CFG, lib=rt.LIB, timeout=300,
                verify_pairs=True, vram=False, out=out / k) for k, flags in OPTIONS.items()}
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hashes = b.binaries(variants["middle"], ["gpu"])["gpu"]
        meta = dict(tasks=tasks, options=OPTIONS, sha256=hashes, hardware=b.hardware(["gpu"]), repeats=5,
                    threads=4, timeout=300, warmup=0, runner=rt.sha(Path(__file__).with_name("bench.py")),
                    remaining=rt.sha(Path(__file__)))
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

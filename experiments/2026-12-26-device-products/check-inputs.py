"""Additional coordinate checks outside the timed series, using the GPU adapter."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import flpq_bench as bench
import flpq_runtime as rt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graph", action="append", required=True)
    parser.add_argument("--grammar", choices=("original", "rewritten", "both"), default="original")
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.gpu_build = args.gpu_build.resolve()
    args.gpu_export = args.gpu_build / "cfra-pairs"
    args.threads, args.gpu_cfg, args.lib, args.timeout = 4, rt.CFG, rt.LIB, 300
    args.verify_pairs, args.gpu_options, args.vram = True, "all,format,lazy,block", False
    os.environ["CFRA_OPTION_STATS"] = "1"
    cases = rt.select(args.graph)
    tasks = bench.plan(cases, "gpu", args.grammar, "match")
    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rt.prepare(cases)
        hashes = bench.binaries(args, ["gpu"])
        args.out.mkdir(parents=True)
        bench.write_json(args.out / "manifest.json", dict(tasks=tasks, options=args.gpu_options, sha256=hashes))
        ok = True
        with (args.out / "checks.jsonl").open("x") as out:
            for case in cases:
                group = [t for t in tasks if t["graph"] == case["graph"]]
                with TemporaryDirectory(dir=args.out) as temp:
                    configs = bench.inputs(case, group, rt.CFG, Path(temp))
                    for task in group:
                        status = bench.verify(args, task, "gpu", configs[task["mode"]], None)
                        folder = args.out / task["graph"] / task["mode"] / "pairs-gpu"
                        record = json.loads((folder / "verification.json").read_text())
                        log = (folder / "stderr").read_text(errors="replace")
                        stats = dict(re.findall(r"^(OptionStats|DeltaTransfers|RowFallbacks): ([0-9 ]+)$", log, re.M))
                        record.update(graph=task["graph"], mode=task["mode"], stats=stats)
                        ok &= status == "exact" and len(stats) == 3
                        out.write(json.dumps(record) + "\n")
                        out.flush()
        bench.require(ok, "See checks.jsonl for incomplete checks")


if __name__ == "__main__":
    main()

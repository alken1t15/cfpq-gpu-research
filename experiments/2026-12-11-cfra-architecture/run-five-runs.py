"""Run five alternating CPU/GPU measurements on the report cases."""
import argparse
import csv
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUN = runpy.run_path(str(HERE / "run-more-pairs.py"))
PAIR = RUN["PAIR"]
SIDES = ("cpu", "gpu")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cfg", type=Path, default=Path("/root/cfpq-homka/CFG_bench"))
    parser.add_argument("--lib", type=Path, default=Path("/root/cfpq-homka/local/lib"))
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--cpu-as-mib", type=int, default=6400)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--gpu-build", type=Path)
    parser.add_argument("--graph", action="append", help="Run selected report graphs only")
    parser.add_argument("--allow-other-cpu", action="store_true", help="Record a different FastMatrix build")
    args = parser.parse_args()
    args.cfg, args.lib, args.out = (p.resolve() for p in (args.cfg, args.lib, args.out))
    if args.gpu_build:
        args.gpu_build = args.gpu_build.resolve()
    selection = HERE / "five-runs-cases.csv"
    with selection.open(newline="") as src:
        cases = list(csv.DictReader(src))
    if args.graph:
        unknown = set(args.graph) - {row["graph"] for row in cases}
        if unknown:
            parser.error(f"Unknown graphs: {', '.join(sorted(unknown))}")
        cases = [row for row in cases if row["graph"] in args.graph]
    args.graphs = [row["graph"] for row in cases]
    PAIR["STOCK"].update(json.loads((HERE / "compact-indexed-smallcpu-builds.json").read_text()))
    manifest, env, cpu, gpu = PAIR["binaries"](args)
    config = dict(manifest, repeats=5, runner_sha256=RUN["sha"](Path(__file__)),
                  cases_sha256=RUN["sha"](selection))
    ledger = args.out / "results.jsonl"
    saved = []
    resume_id = None
    if args.resume:
        previous = json.loads((args.out / "manifest.json").read_text())
        for key in ("cpu", "gpu", "libraries", "cpu_source", "modes", "timeout",
                    "cpu_as_mib", "threads", "script_sha256", "graphs", "cases_sha256", "repeats"):
            if previous[key] != config[key]:
                raise ValueError(f"Cannot resume with different {key}")
        saved = [json.loads(line) for line in ledger.read_text().splitlines()]
        expected = [(row["graph"], n) for row in cases for n in range(1, 6)]
        if [(r["graph"], r["pair"]) for r in saved] != expected[:len(saved)]:
            raise ValueError("Existing log is not a prefix of the requested run")
        resume_id = f"resume-{len(saved)}"
        resume_path = args.out / f"{resume_id}.json"
        attempt = 1
        while resume_path.exists():
            attempt += 1
            resume_id = f"resume-{len(saved)}-{attempt}"
            resume_path = args.out / f"{resume_id}.json"
        with resume_path.open("x") as record:
            json.dump(dict(config, prior_pairs=len(saved)), record, indent=2)
            record.write("\n")
    else:
        args.out.mkdir(parents=True)
        (args.out / "manifest.json").write_text(json.dumps(config, indent=2) + "\n")
    completed = {(r["graph"], r["pair"]): r for r in saved}
    registry = json.loads((RUN["DATA"] / "registry.json").read_text())["graphs"]
    with ledger.open("a" if args.resume else "x", buffering=1) as log:
        for i, row in enumerate(cases):
            graph = row["graph"]
            if (graph, 5) in completed:
                continue
            print("prepare", graph, flush=True)
            RUN["QUERIES"][registry[graph]["category"]] = row["grammar"]
            with TemporaryDirectory() as tmp:
                inputs, case, opts = RUN["prepare"](graph, Path(tmp))
                if inputs["expected"] != int(row["expected"]):
                    raise ValueError(graph)
                commands = {
                    "cpu": ([cpu, "-t", "-a", "CFL_adv", "-efbl", "-c", case], args.cfg, env["cpu"]),
                    "gpu": ([gpu, *opts], RUN["ROOT"], env["gpu"]),
                }
                (args.out / graph).mkdir(exist_ok=args.resume)
                for n in range(1, 6):
                    if (graph, n) in completed:
                        if any(completed[graph, n][key] != value for key, value in inputs.items()):
                            raise ValueError(f"{graph}: prepared input changed")
                        continue
                    order = SIDES[::-1] if (i + n) % 2 else SIDES
                    results = {}
                    for side in order:
                        print("start", graph, n, side, flush=True)
                        log_dir = args.out / graph / f"{n}-{side}"
                        if log_dir.exists():
                            log_dir = log_dir.with_name(f"{log_dir.name}-{resume_id}")
                        result = PAIR["measure"](side, commands[side], log_dir, args, inputs)
                        result["log_dir"] = log_dir.name
                        results[side] = result
                        print(side, result["exit_code"], result["pairs"], result["wall_seconds"], flush=True)
                    print(json.dumps(dict(**inputs, pair=n, order=order, variants=results)), file=log)
    if PAIR["binaries"](args)[0] != manifest:
        raise RuntimeError("Run configuration changed")


if __name__ == "__main__":
    main()

"""Time CFRA through CFG_bench on the 40 validated CPU solver inputs."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUN = runpy.run_path(str(HERE / "run-more-pairs.py"))
PAIR = RUN["PAIR"]
ROOT, DATA, sha = (RUN[k] for k in ("ROOT", "DATA", "sha"))
RESULT = re.compile(r"Result:\s*(\d+) \(Return code: 0\) \[OK\] \(([0-9.]+) sec\)")


def build_manifest(args, binary, env):
    libraries = {}
    for executable in (binary, args.cfra):
        linked = subprocess.check_output(["ldd", executable], text=True, env=env)
        if "not found" in linked:
            raise RuntimeError(linked)
        for path in re.findall(r"=> (/.+?) +\(0x[0-9a-f]+\)", linked):
            if Path(path).name.startswith(("libcubool.", "libgraphblas.", "liblagraph.", "liblagraphx.")):
                libraries[Path(path).name] = sha(Path(path))
    stock_lib = (HERE / "compact-indexed-installed.sha256").read_text().splitlines()[1].split()[0]
    if libraries.get("libcubool.so") != stock_lib:
        raise ValueError("This series requires the verified stock cuBool binary")
    return dict(cfg_sha256=sha(binary), cfra_sha256=sha(args.cfra), libraries=libraries,
                adapter_patch_sha256=sha(ROOT / "scripts/cfg-bench-cfra-gpu.patch"),
                cpu_results_sha256=sha(HERE / "cpu-solver-five.jsonl"),
                cfg_revision=subprocess.check_output(
                    ["git", "-C", args.cfg, "rev-parse", "HEAD"], text=True).strip(),
                timeout_seconds=args.timeout, repeats=5, per_graph_warmup=0,
                mode="CFRA_gpu -t / CFRA incremental", timer="SolverTime",
                grammar_source="FLPQ original" if args.original_grammar else "CPU series")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfg", type=Path, required=True)
    parser.add_argument("--cfra", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graph", action="append", help="Repeat to select specific report graphs")
    parser.add_argument("--original-grammar", action="store_true",
                        help="Use the original FLPQ grammar instead of the CPU series rewrite")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    args.cfg, args.cfra, args.out = (p.resolve() for p in (args.cfg, args.cfra, args.out))
    binary = args.cfg / "build/cfg_bench"
    if args.timeout <= 0 or not binary.is_file() or not args.cfra.is_file():
        parser.error("Provide built CFG_bench and CFRA binaries and a positive timeout")
    env = dict(os.environ, CFRA_BIN=str(args.cfra))
    env.pop("LD_PRELOAD", None)
    references = {
        row["graph"]: row
        for row in map(json.loads, (HERE / "cpu-solver-five.jsonl").read_text().splitlines())
    }
    if args.graph and set(args.graph) - references.keys():
        parser.error("Unknown graph")
    manifest = build_manifest(args, binary, env)
    args.out.mkdir(parents=True)
    os.environ.setdefault("TMPDIR", str(args.out))
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    registry = json.loads((DATA / "registry.json").read_text())["graphs"]
    failed = False
    with (args.out / "results.jsonl").open("x", buffering=1) as log:
        for name, reference in references.items():
            if args.graph and name not in args.graph:
                continue
            grammar = reference["grammar"]
            RUN["QUERIES"][registry[name]["category"]] = grammar
            print(f"PREPARE {name}", flush=True)
            with TemporaryDirectory(dir=args.out) as tmp:
                inputs, case, _ = RUN["prepare"](name, Path(tmp))
                for key, value in inputs.items():
                    if reference[key] != value:
                        raise ValueError(f"{name}: CPU/GPU input mismatch in {key}")
                with case.open(newline="") as source:
                    graph, rules, expected = next(csv.reader(source))
                rules_digest = reference["grammar_sha256"] if args.original_grammar else reference["cpu_grammar_sha256"]
                if not args.original_grammar and reference["cpu_grammar"] != grammar:
                    rules = args.cfg / "data/grammars" / reference["cpu_grammar"]
                if sha(Path(rules)) != rules_digest:
                    raise ValueError(f"{name}: unexpected grammar digest")
                config = Path(tmp) / "gpu.csv"
                config.write_text(f"{graph},{rules},{expected}\n")
                command = [binary, "-t", "-a", "CFRA_gpu", "-c", config]
                (args.out / name).mkdir()
                for n in range(1, 6):
                    print(f"START {name} {n}", flush=True)
                    record, stdout = PAIR["launch"](command, args.cfg, env, args.out / name / str(n), args, False)
                    match = RESULT.search(stdout)
                    valid = bool(match and record["exit_code"] == 0 and int(match[1]) == inputs["expected"])
                    failed |= not valid
                    result = dict(inputs, solver_grammar=Path(rules).name,
                                  solver_grammar_sha256=rules_digest, repeat=n,
                                  **record, reference_match=valid, pairs=int(match[1]) if match else None,
                                  solver_seconds=float(match[2]) if valid else None)
                    print(json.dumps(result), file=log)
                    print(name, n, result["pairs"], result["solver_seconds"], result["exit_code"], flush=True)
    if build_manifest(args, binary, env) != manifest:
        raise RuntimeError("Run configuration changed")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())

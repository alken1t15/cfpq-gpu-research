"""Alternate two cuBool libraries on the original FLPQ grammars via CFG_bench."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "run-gpu-solver-five.py"))
ROOT, sha = S["ROOT"], S["sha"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Contains cfra, base/ and new/ with libcubool.so")
    parser.add_argument("--cfg", type=Path, default=ROOT / "build/cfg-bench-cfra-gpu")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--name", default="series")
    parser.add_argument("--graphs", nargs="+")
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--baseline-sha256", help="Pin a later cuBool baseline for a new paired experiment")
    args = parser.parse_args()
    w, cfg = args.work.resolve(), args.cfg.resolve()
    out = w / args.name
    out.mkdir()
    os.environ["TMPDIR"] = str(w)
    binary, cfra = cfg / "build/cfg_bench", w / "cfra"
    old = json.loads((HERE / "gpu-original-five-builds.json").read_text())
    refs = {r["graph"]: r for r in map(json.loads, (HERE / "cpu-solver-five.jsonl").read_text().splitlines())}
    graphs = args.graphs or list(refs)
    if len(set(graphs)) != len(graphs) or set(graphs) - refs.keys():
        parser.error("Expected distinct graphs from the catalog")
    envs = {}
    for version in ("base", "new"):
        env = dict(os.environ, CFRA_BIN=str(cfra), OMP_NUM_THREADS="4", LD_LIBRARY_PATH=str(w / version))
        for key in ("LD_PRELOAD", "CFRA_PAIRS"):
            env.pop(key, None)
        linked = subprocess.check_output(["ldd", cfra], env=env, text=True)
        if str(w / version / "libcubool.so") not in linked:
            raise RuntimeError(linked)
        envs[version] = env

    def hashes():
        return {key: sha(path) for key, path in dict(cfg=binary, cfra=cfra,
                base=w / "base/libcubool.so", new=w / "new/libcubool.so").items()}

    before = hashes()
    if (before["cfg"] != old["cfg_sha256"] or before["cfra"] != old["cfra_sha256"]
            or before["base"] != (args.baseline_sha256 or old["libraries"]["libcubool.so"])):
        raise ValueError("Unexpected baseline")
    (out / "manifest.json").write_text(json.dumps(dict(sha256=before, timeout=args.timeout,
        graphs=graphs, repeats=5, reverse=args.reverse, omp=4, warmup=0, grammar="original"), indent=2))
    with (out / "results.jsonl").open("x", buffering=1) as log:
        for name in graphs:
            i = list(refs).index(name)
            ref = refs[name]
            folder = out / name
            folder.mkdir()
            work = w / "inputs" / name
            case = work / "cfg" / name / "case.csv"
            if not case.exists():
                work.mkdir(parents=True)
                S["RUN"]["QUERIES"][ref["category"]] = ref["grammar"]
                _, case, _ = S["RUN"]["prepare"](name, work)
            with case.open() as src:
                (graph, rules, expected), = csv.reader(src)
            if (sha(Path(graph)) != ref["cfg_bench_graph"] or sha(Path(rules)) != ref["grammar_sha256"]
                    or int(expected) != ref["expected"]):
                raise ValueError(name)
            cmd = [binary, "-t", "-a", "CFRA_gpu", "-c", case]
            for n in range(5):
                order = ("new", "base") if (i + n + args.reverse) % 2 else ("base", "new")
                for pos, version in enumerate(order):
                    record, stdout = S["PAIR"]["launch"](cmd, cfg, envs[version],
                        folder / f"{n+1}-{version}", args, False)
                    match = S["RESULT"].search(stdout)
                    valid = bool(match and record["exit_code"] == 0 and int(match[1]) == ref["expected"])
                    result = dict(graph=name, repeat=n+1, position=pos+1, version=version, **record,
                                  pairs=int(match[1]) if match else None, reference_match=valid,
                                  solver_seconds=float(match[2]) if valid else None)
                    print(json.dumps(result), file=log)
                    print(name, n+1, version, result["pairs"], result["solver_seconds"], flush=True)
                    if not valid:
                        raise RuntimeError(result)
    if hashes() != before:
        raise ValueError("Binaries changed")


if __name__ == "__main__":
    main()

"""Repeat the 40 FLPQ CPU cases with the solver's internal timer."""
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
ROOT = RUN["ROOT"]
CFG = Path("/root/cfpq-homka/CFG_bench")
LIB = Path("/root/cfpq-homka/local/lib")
OUT = ROOT / "data/flpq-all/cpu-solver-five-20261221"
REWRITTEN = {"java_points_to.cnf": "java_points_to_rewritten.cnf",
             "c_alias.cnf": "c_alias_rewritten.cnf"}


def main():
    stock = json.loads((HERE / "five-runs-builds.json").read_text())
    cpu = CFG / "build/cfg_bench"
    assert RUN["sha"](cpu) == stock["cpu"]
    assert subprocess.check_output(["git", "-C", CFG, "rev-parse", "HEAD"], text=True).strip() == stock["cpu_source"]
    for path, digest in stock["libraries"].items():
        if path.startswith(str(LIB) + "/"):
            assert RUN["sha"](Path(path)) == digest
    env = dict(os.environ, LD_LIBRARY_PATH=str(LIB), OMP_NUM_THREADS="4")
    env.pop("LD_PRELOAD", None)
    with (HERE / "five-runs-cases.csv").open(newline="") as src:
        cases = list(csv.DictReader(src))
    registry = json.loads((RUN["DATA"] / "registry.json").read_text())["graphs"]
    OUT.mkdir()
    manifest = dict(cpu=stock["cpu"], libraries={p: h for p, h in stock["libraries"].items()
                                                if p.startswith(str(LIB)+"/")},
                    cpu_source=stock["cpu_source"], threads=4, repeats=5, timeout=300,
                    cpu_as_mib=6400, mode="CFL_adv -t -efbl", timer="adapter.run",
                    cases_sha256=RUN["sha"](HERE / "five-runs-cases.csv"))
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    with (OUT / "results.jsonl").open("x", buffering=1) as log:
        for row in cases:
            name, grammar, expected = row["graph"], row["grammar"], int(row["expected"])
            RUN["QUERIES"][registry[name]["category"]] = grammar
            with TemporaryDirectory() as tmp:
                inputs, case, _ = RUN["prepare"](name, Path(tmp))
                assert inputs["expected"] == expected
                graph, original, _ = next(csv.reader(case.open()))
                rules = CFG / "data/grammars" / REWRITTEN[grammar] if grammar in REWRITTEN else Path(original)
                config = Path(tmp) / "cpu.csv"
                with config.open("w") as dst:
                    csv.writer(dst).writerow([graph, str(rules), expected])
                meta = dict(inputs, original_grammar=grammar, cpu_grammar=rules.name,
                            cpu_grammar_sha256=RUN["sha"](rules))
                (OUT / name).mkdir()
                for n in range(1, 6):
                    folder = OUT / name / str(n)
                    print(name, rules.name, n, flush=True)
                    record, stdout = PAIR["launch"](
                        [cpu, "-t", "-a", "CFL_adv", "-efbl", "-c", config],
                        CFG, env, folder, type("Args", (), {"timeout": 300, "cpu_as_mib": 6400})(), True)
                    clean = re.sub(r"\x1b\[[0-9;]*m", "", stdout)
                    match = re.search(r"Result:\s*(\d+) \(Return code: 0\) \[OK\] \(([0-9.]+) sec\)", clean)
                    valid = bool(match and record["exit_code"] == 0 and int(match[1]) == expected)
                    result = dict(meta, repeat=n, **record, reference_match=valid,
                                  pairs=int(match[1]) if match else None,
                                  solver_seconds=float(match[2]) if valid else None)
                    print(json.dumps(result), file=log)
                    print(result["exit_code"], result["pairs"], result["solver_seconds"], flush=True)


if __name__ == "__main__":
    main()

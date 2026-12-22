"""Verify the GPU adapter's graph format and rewritten grammars by exact pair digests."""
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
ROOT, DATA, sha = (RUN[k] for k in ("ROOT", "DATA", "sha"))
DIAGNOSTIC = runpy.run_path(str(HERE / "run-cfra.py"))


def load(name):
    return map(json.loads, (HERE / f"{name}.jsonl").read_text().splitlines())


def instrument(name, code, profile):
    code = DIAGNOSTIC["instrument"](name, code, profile)
    if name != "main.cpp":
        return code
    anchor = "        CflrResult result;"
    return DIAGNOSTIC["insert_once"]("#include <cstdlib>\n" + code, anchor, """\
        if (const char* path = std::getenv("CFRA_CUBOOL_ERROR_LOG"))
            CB_CHECK(cuBool_SetupLogging(path, CUBOOL_HINT_LOG_ERROR));
""" + anchor)


def export(binary, graph, rules, env, cfg, work, reference, expected):
    pairs = work / "pairs.bin"
    lib_log = work / "cubool.log"
    try:
        result = subprocess.run(
            [binary, "--graph", graph, "--grammar", rules, "--cfg-bench-input",
             "--algo", "incremental", "--solver-time"],
            env=dict(env, CFRA_PAIRS=str(pairs), CFRA_CUBOOL_ERROR_LOG=str(lib_log)),
            cwd=cfg, timeout=300, capture_output=True, text=True,
        )
    except subprocess.TimeoutExpired:
        return dict(status="timeout", timeout_seconds=300)
    if result.returncode:
        message = lib_log.read_text(errors="replace").strip() if lib_log.exists() else result.stderr.strip()
        return dict(status="execution_error", exit_code=result.returncode, error=message.replace(str(ROOT), "/project"))
    count = re.search(r"^#SEdges: (\d+)$", result.stdout, re.MULTILINE)
    digest = sha(pairs)
    exact = (bool(count) and int(count[1]) == expected
             and pairs.stat().st_size == 8 * expected and digest == reference)
    return dict(status="exact" if exact else "coordinate_mismatch", pairs_sha256=digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfg", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--original-grammar", action="store_true",
                        help="Check original FLPQ grammars for cases rewritten in the CPU series")
    args = parser.parse_args()
    cfg, build, lib, out = (p.resolve() for p in (args.cfg, args.build, args.lib, args.out))
    stock_exe, stock_lib = [line.split()[0] for line in
                            (HERE / "compact-indexed-installed.sha256").read_text().splitlines()]
    stock = ROOT / "src/cfra/build-gpu-cuda124/cfra"
    if sha(lib / "libcubool.so") != stock_lib or sha(stock) != stock_exe:
        raise ValueError("Expected the same cuBool as the timed GPU build")
    references = {
        row["graph"]: row["reference"]["exports"][0]["sha256"]
        for row in load("compact-indexed-exact")
        if row["graph"] in {"atom", "jsonpath"}
    }
    references.update((row["graph"], row["reference_export_sha256"])
                      for row in load("cpu-reference-audit-extra-exact") if row["exact"])
    references.update((row["graph"], row["reference_sha256"])
                      for row in load("cpu-solver-five-exact-extra") if row["exact"])
    references.update((row["graph"], row["hashes"]["rewritten"])
                      for row in load("cpu-reference-audit-threads-exact") if row.get("equal"))
    inputs = {row["graph"]: row for row in load("cpu-solver-five")}
    registry = json.loads((DATA / "registry.json").read_text())["graphs"]
    out.mkdir(parents=True)
    os.environ.setdefault("TMPDIR", str(out))
    relink = DIAGNOSTIC["relink"]
    relink.__globals__["instrument"] = instrument
    binary = relink(ROOT, out / "diagnostic", diagnostic=True, build=build)
    env = dict(os.environ, LD_LIBRARY_PATH=str(lib))
    env.pop("LD_PRELOAD", None)
    with (out / "results.jsonl").open("x", buffering=1) as log:
        for name, reference in references.items():
            saved = inputs[name]
            rewritten = saved["cpu_grammar"] != saved["grammar"]
            if args.original_grammar and not rewritten:
                continue
            RUN["QUERIES"][registry[name]["category"]] = saved["grammar"]
            with TemporaryDirectory(dir=out) as tmp:
                work = Path(tmp)
                prepared, config, native_options = RUN["prepare"](name, work)
                if any(saved[key] != value for key, value in prepared.items()):
                    raise ValueError(f"{name}: CPU/GPU input mismatch")
                with config.open(newline="") as src:
                    graph, original_rules, _ = next(csv.reader(src))
                rules = original_rules
                if rewritten and not args.original_grammar:
                    rules = cfg / "data/grammars" / saved["cpu_grammar"]
                digest = saved["grammar_sha256"] if args.original_grammar else saved["cpu_grammar_sha256"]
                if sha(Path(rules)) != digest:
                    raise ValueError(f"{name}: grammar mismatch")
                expected = prepared["expected"]
                result = export(binary, graph, rules, env, cfg, work, reference, expected)
                record = dict(graph=name, expected=expected, reference_sha256=reference,
                              graph_sha256=saved["cfg_bench_graph"],
                              grammar_sha256=digest, **result)
                if result["status"] in {"execution_error", "timeout"} and rules != original_rules:
                    if result["status"] == "execution_error":
                        try:
                            old = subprocess.run(
                                [stock, *native_options[:2], "--grammar", rules, "--algo", "incremental"],
                                env=env, cwd=cfg, timeout=300, capture_output=True, text=True,
                            )
                            record["stock_rewritten_control"] = dict(
                                exit_code=old.returncode, stderr=old.stderr.strip().replace(str(ROOT), "/project"))
                        except subprocess.TimeoutExpired:
                            record["stock_rewritten_control"] = dict(status="timeout", timeout_seconds=300)
                    original = work / "original"
                    original.mkdir()
                    record["original_grammar_control"] = export(
                        binary, graph, original_rules, env, cfg, original, reference, expected)
                print(json.dumps(record), file=log)
                if result["status"] == "coordinate_mismatch":
                    raise ValueError(f"{name}: pair coordinates differ")
                print(f"{result['status'].upper()} {name}: {expected}", flush=True)


if __name__ == "__main__":
    main()

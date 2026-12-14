"""Verify the compact plan, exported coordinates and CUDA resource use separately from timings."""
import argparse
import json
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REF = runpy.run_path(str(HERE / "run-shared-right-diagnostics.py"))
R = REF["RUNNER"]
LARGE = runpy.run_path(str(HERE / "large-java-name.py"))
SHA = REF["sha256"]
ROOT = R["ROOT"]
BUILD = LARGE["GPU"]


def diagnostic(folder, profile):
    """Add counters only to a temporary diagnostic translation unit."""
    relink = R["relink"]
    globals_ = relink.__globals__
    original = globals_["instrument"]

    def instrument(name, code, enabled):
        code = original(name, code, enabled)
        if name != "incremental_algo/incremental_algo.cpp":
            return code
        anchor = "    const auto& complex_rules = compact.active ? compact.ordinary : full_rules;"
        return R["insert_once"]("#include <cstdio>\n" + code, anchor, anchor + r'''
    std::fprintf(stderr, "RULES %zu %zu\n", full_rules.size(), complex_rules.size());
    for (const auto& g : compact.groups)
        std::fprintf(stderr, "COMPACT %s %s %d %zu\n", g.source.c_str(), g.target.c_str(),
                     int(g.publish_first), g.flags.size());
''')

    globals_["instrument"] = instrument
    try:
        return relink(ROOT, folder, diagnostic=True, profile=profile, build=BUILD)
    finally:
        globals_["instrument"] = original


def plan(stderr):
    (total, ordinary), = re.findall(r"^RULES (\d+) (\d+)$", stderr, re.M)
    jobs = re.findall(r"^COMPACT (\S+) (\S+) ([01]) (\d+)$", stderr, re.M)
    return dict(total=int(total), ordinary=int(ordinary), groups=[
        dict(source=s, target=t, phase=1 if int(p) else 2, candidates=int(n)) for s, t, p, n in jobs])


def large(args):
    out = args.out.resolve()
    out.mkdir(parents=True)
    records = {}
    for series in ("main", "extra"):
        for line in (HERE / f"large-java-name-{series}.jsonl").read_text().splitlines():
            r = json.loads(line)
            records[r["graph"]] = r
        for line in (HERE / f"large-java-name-verify-{series}.jsonl").read_text().splitlines():
            r = json.loads(line)
            records[r["graph"]]["cpu_export_sha256"] = r.get("exports", {}).get("cpu")
    with TemporaryDirectory() as tmp, (out / "results.jsonl").open("x", buffering=1) as log:
        binary = diagnostic(Path(tmp) / "diag", args.profile)
        lib = BUILD / "cuBool/cubool/libcubool.so"
        meta = dict(source=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                    diagnostic=SHA(binary), cuBool=SHA(lib), script=SHA(Path(__file__)))
        (out / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
        for graph in args.graphs:
            print("Preparing", graph, flush=True)
            folder = out / graph
            with TemporaryDirectory() as work:
                inputs, _, opts = LARGE["prepare"](graph, Path(work))
                if any(records[graph][k] != v for k, v in inputs.items()):
                    raise ValueError(f"{graph}: inputs changed")
                expected = inputs["expected"]
                if expected is None:
                    raise ValueError(f"{graph}: missing reference")
                tracer = ("nsys", "profile", "--trace=cuda,nvtx", "--sample=none", "--cpuctxsw=none",
                          "--cuda-memory-usage=true", "--export=sqlite", f"--output={folder / 'cuda'}")
                row = dict(**inputs)
                try:
                    row["diagnostic"] = R["run"](binary, opts[:-2], folder, expected, export=not args.profile,
                                                 profiler=tracer if args.profile else (), library_dir=lib.parent)
                except subprocess.CalledProcessError as ex:
                    row["exit_code"] = ex.returncode
                    row["error"] = (folder / "stderr").read_text(errors="replace")[-500:]
                else:
                    if args.profile:
                        row["profile"] = REF["profile_summary"](folder)
                    else:
                        ref = REF["verify_reference"](graph, inputs["grammar"], expected,
                                                      [folder / "pairs.bin"], args.checker.resolve())
                        cpu = records[graph].get("cpu_export_sha256")
                        if cpu and ref["exports"][0]["sha256"] != cpu:
                            raise ValueError(f"{graph}: GPU export differs from verified FastMatrix result")
                        row.update(reference=ref, cpu_export_sha256=cpu)
                stderr = (folder / "stderr").read_text(errors="replace")
                if "RULES " in stderr:
                    row["plan"] = plan(stderr)
                print(json.dumps(row), file=log)
                print(graph, row.get("error", row.get("diagnostic")), row.get("plan"), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--checker", type=Path, required=True)
    parser.add_argument("--graphs", nargs="+", required=True)
    parser.add_argument("--profile", action="store_true")
    large(parser.parse_args())

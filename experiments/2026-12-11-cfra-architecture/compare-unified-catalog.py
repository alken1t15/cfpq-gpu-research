"""Compare the regular CUDA executable against a known-good CFRA build."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


runner = runpy.run_path(str(Path(__file__).with_name("run-cfra.py")))
sha256 = runner["IMPORTER"]["sha256"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--graphs", nargs="+", help="Repeat a subset of the catalog cases")
    parser.add_argument("--baseline-library-dir", type=Path)
    parser.add_argument("--candidate-library-dir", type=Path)
    args = parser.parse_args()
    binaries = {"baseline": args.baseline.resolve(strict=True),
                "candidate": args.candidate.resolve(strict=True)}
    library_dirs = {"baseline": args.baseline_library_dir, "candidate": args.candidate_library_dir}
    libraries = {}
    for name, binary in binaries.items():
        directory = library_dirs[name] or binary.parent / "cuBool/cubool"
        library = (directory / "libcubool.so").resolve(strict=True)
        env = dict(os.environ, LD_LIBRARY_PATH=str(library.parent))
        env.pop("LD_PRELOAD", None)
        dependencies = subprocess.check_output(["ldd", str(binary)], env=env, text=True)
        if f"libcubool.so => {library} " not in dependencies:
            raise ValueError(f"{name} resolved an unexpected cuBool library")
        libraries[name] = library

    out = args.out.resolve()
    out.mkdir()
    manifest = {
        "source": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "variants": {name: {"path": str(binary), "binary_sha256": sha256(binary),
                            "library_path": str(libraries[name]), "library_sha256": sha256(libraries[name])}
                     for name, binary in binaries.items()},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    with runner["PROFILE"].with_name("store-filter-cases.csv").open(newline="") as selection:
        cases = [(row["graph"], row["grammar"]) for row in csv.DictReader(selection)]
    cases.append(("gson", "java_points_to.cnf"))
    if args.graphs:
        grammar_for_graph = dict(cases)
        if unknown := set(args.graphs).difference(grammar_for_graph):
            parser.error(f"Unknown graphs: {', '.join(sorted(unknown))}")
        cases = [(graph, grammar_for_graph[graph]) for graph in args.graphs]
    with (out / "results.jsonl").open("w", buffering=1) as results:
        for i, (graph, grammar) in enumerate(cases):
            with TemporaryDirectory() as work:
                args_for_graph, expected, inputs = runner["prepare"](graph, Path(work), grammar)
                for repeat in range(2):
                    order = list(binaries)
                    if (i + repeat) % 2:
                        order.reverse()
                    variants = {}
                    for name in order:
                        print(f"START {graph} {repeat + 1} {name}", flush=True)
                        variants[name] = runner["run"](
                            binaries[name], args_for_graph, out / graph / f"{repeat + 1}-{name}",
                            expected, algo="incremental", library_dir=libraries[name].parent)
                    row = dict(graph=graph, grammar=grammar, pair=repeat + 1, inputs=inputs,
                               order=order, variants=variants)
                    print(json.dumps(row), file=results)
                    print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()

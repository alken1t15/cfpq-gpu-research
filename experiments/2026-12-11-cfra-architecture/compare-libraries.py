"""Compare cuBool variants on the same CFRA executable with full pair validation."""

import argparse
import filecmp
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
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--pool", action="store_true")
    parser.add_argument("--candidate-first", action="store_true")
    parser.add_argument("--graphs", nargs="+", required=True)
    parser.add_argument("--pairs", type=int, default=2)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.pairs < 1:
        parser.error("--pairs must be positive")
    out = args.out.resolve()
    out.mkdir()
    libraries = {name: path.resolve(strict=True) for name, path in
                 (("baseline", args.baseline), ("candidate", args.candidate))}
    with TemporaryDirectory() as work:
        scratch = Path(work)
        binary = runner["relink"](runner["ROOT"], scratch / "solver", diagnostic=True)
        for library in libraries.values():
            env = dict(os.environ, LD_LIBRARY_PATH=str(library.parent))
            env.pop("LD_PRELOAD", None)
            deps = subprocess.check_output(["ldd", str(binary)], text=True, env=env)
            if f"libcubool.so => {library} " not in deps:
                raise ValueError(f"Unexpected cuBool resolution: {deps}")
        manifest = dict(binary=sha256(binary), libraries={key: sha256(path) for key, path in libraries.items()},
                        pool=args.pool, commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip())
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        with (out / "results.jsonl").open("w", buffering=1) as results:
            for graph in args.graphs:
                directory = scratch / graph
                directory.mkdir()
                solver_args, expected, inputs = runner["prepare"](graph, directory)
                for index in range(args.pairs):
                    order = list(libraries)
                    if (index + args.candidate_first) % 2:
                        order.reverse()
                    metrics, files = {}, {}
                    for name in order:
                        print("START", graph, index + 1, name, flush=True)
                        folder = out / graph / f"{index+1}-{name}"
                        metrics[name] = runner["run"](binary, solver_args, folder, expected, export=True,
                                                      library=libraries[name], private_pool=args.pool and name == "candidate")
                        files[name] = folder / "pairs.bin"
                    if not filecmp.cmp(files["baseline"], files["candidate"], shallow=False):
                        raise ValueError(f"Different answers for {graph}")
                    result = dict(graph=graph, pair=index+1, inputs=inputs, order=order, variants=metrics,
                                  equal=True, relation_sha256=sha256(files["candidate"]))
                    print(json.dumps(result), file=results)
                    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()

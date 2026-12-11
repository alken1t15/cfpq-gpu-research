"""Count products with a shared input inside each CFRA delta phase."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


RUNNER = runpy.run_path(str(Path(__file__).with_name("run-cfra.py")))
ROOT = RUNNER["ROOT"]
BUILD = ROOT / "src/cfra/build-gpu-cuda124"
LIBRARY = BUILD / "cuBool/cubool"


def instrument(name, code, profile):
    code = RUNNER["instrument"](name, code, profile)
    if name != "incremental_algo/incremental_algo.cpp":
        return code
    replace = RUNNER["insert_once"]
    code = replace("#include <cstdio>\n" + code, "        MatrixStore tmp(n);", r"""        MatrixStore tmp(n);
        const auto measure = [&](unsigned phase, const std::string& symbol,
                                 cuBool_Matrix lhs, cuBool_Matrix rhs,
                                 cuBool_Index left_nnz, cuBool_Index right_nnz) {
            const auto out = tmp.get_ensure(symbol);
            const auto start = std::chrono::steady_clock::now();
            CB_CHECK(cuBool_MxM(out, lhs, rhs, CUBOOL_HINT_ACCUMULATE));
            const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - start).count();
            std::fprintf(stderr, "CFRA_BATCH;%d;%u;%p;%p;%p;%u;%u;%lld\n", iter, phase,
                static_cast<void*>(out), static_cast<void*>(lhs), static_cast<void*>(rhs),
                left_nnz, right_nnz, static_cast<long long>(ns));
        };""")
    for phase, (left, right, left_store, right_store) in enumerate(
        (("mb", "dmc", "M", "DM"), ("dmb", "mc", "DM", "M"))
    ):
        code = replace(code, f"            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), {left}, {right}, CUBOOL_HINT_ACCUMULATE));",
                       f"            measure({phase}, a, {left}, {right}, {left_store}.nvals_of(b), {right_store}.nvals_of(c));")
    return code


def summarize(path):
    groups = {"left": defaultdict(list), "right": defaultdict(list)}
    operations = set()
    destinations = set()
    repeat_to_same_output = repeated_products = 0
    calls = elapsed_ns = 0
    with path.open() as stream:
        for line in stream:
            if not line.startswith("CFRA_BATCH;"):
                continue
            _, iteration, phase, out, left, right, left_nnz, right_nnz, ns = line.rstrip().split(";")
            ns = int(ns)
            common = (iteration, phase)
            key = (*common, left, right)
            destination = (*key, out)
            repeated_products += key in operations
            repeat_to_same_output += destination in destinations
            operations.add(key)
            destinations.add(destination)
            calls += 1
            elapsed_ns += ns
            groups["left"][(*common, left)].append((out, int(right_nnz), ns))
            groups["right"][(*common, right)].append((out, int(left_nnz), ns))
    result = dict(calls=calls, elapsed_api_ns=elapsed_ns,
                  repeated_products=repeated_products,
                  repeated_to_same_output=repeat_to_same_output)
    for side, same_input in groups.items():
        widths = Counter(len(products) for products in same_input.values())
        candidates = [products for products in same_input.values() if len({out for out, _, _ in products}) >= 2]
        result[side] = dict(group_widths=dict(sorted(widths.items())),
                            groups_with_independent_outputs=len(candidates),
                            calls_in_independent_groups=sum(map(len, candidates)),
                            independent_groups_api_ns=sum(ns for products in candidates for _, _, ns in products),
                            independent_groups_with_all_varying_nnz_le_32=sum(
                                all(nnz <= 32 for _, nnz, _ in products) for products in candidates))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graphs", nargs="+")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir()
    with RUNNER["PROFILE"].with_name("store-filter-cases.csv").open(newline="") as cases:
        grammars = {row["graph"]: row["grammar"] for row in csv.DictReader(cases)}
    grammars["gson"] = "java_points_to.cnf"
    graphs = args.graphs or list(grammars)
    if unknown := set(graphs).difference(grammars):
        parser.error(f"Unknown graphs: {', '.join(sorted(unknown))}")
    sha256 = RUNNER["IMPORTER"]["sha256"]
    manifest = dict(source=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    release_sha256=sha256(BUILD / "cfra"), library_sha256=sha256(LIBRARY / "libcubool.so"))
    relink = RUNNER["relink"]
    relink.__globals__.update(BUILD=BUILD, instrument=instrument)
    with TemporaryDirectory() as work, (out / "results.jsonl").open("x", buffering=1) as results:
        work = Path(work)
        binary = relink(ROOT, work / "instrumented", diagnostic=True)
        manifest["diagnostic_sha256"] = sha256(binary)
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        for graph in graphs:
            print(f"START {graph}", flush=True)
            working = work / graph
            working.mkdir()
            argv, expected, inputs = RUNNER["prepare"](graph, working, grammars[graph])
            folder = out / graph
            metrics = RUNNER["run"](binary, argv, folder, expected, library_dir=LIBRARY)
            record = dict(graph=graph, metrics=metrics, inputs=inputs, **summarize(folder / "stderr"))
            print(json.dumps(record), file=results)
            print(f"DONE {graph}: {record['calls']} MxM, {metrics['pairs']} pairs", flush=True)


if __name__ == "__main__":
    main()

"""Measure candidates and known pairs in CFRA Incremental using the release cuBool."""

import argparse
import csv
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
RUNNER = runpy.run_path(str(HERE / "run-cfra.py"))
ROOT = RUNNER["ROOT"]
BUILD = ROOT / "src/cfra/build-gpu-cuda124"
LIBRARY = BUILD / "cuBool/cubool"
EXACT_GRAPHS = {"avrora", "jiaozi", "jsonpath"}
MXM_PREFIX = "CFRA_DELTA;"


def instrument(name, code, profile):
    code = RUNNER["instrument"](name, code, profile)
    if name != "incremental_algo/incremental_algo.cpp":
        return code
    edit = RUNNER["insert_once"]
    code = edit("#include <cstdio>\n" + code, "        MatrixStore tmp(n);", """        MatrixStore tmp(n);
        struct DeltaProfile {
            std::uint64_t mxm_calls = 0;
            std::uint64_t mxm_ns = 0;
        };
        std::unordered_map<std::string, DeltaProfile> by_symbol;
        const auto elapsed_ns = [](auto started) {
            return std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - started).count();
        };
        const auto measure_mxm = [&](const std::string& symbol, cuBool_Matrix lhs, cuBool_Matrix rhs) {
            const auto out = tmp.get_ensure(symbol);
            const auto started = std::chrono::steady_clock::now();
            CB_CHECK(cuBool_MxM(out, lhs, rhs, CUBOOL_HINT_ACCUMULATE));
            const auto ns = elapsed_ns(started);
            auto& counters = by_symbol[symbol];
            ++counters.mxm_calls;
            counters.mxm_ns += ns;
        };""")
    for lhs, rhs in (("mb", "dmc"), ("dmb", "mc")):
        code = edit(
            code, f"            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), {lhs}, {rhs}, CUBOOL_HINT_ACCUMULATE));",
            f"            measure_mxm(a, {lhs}, {rhs});",
        )
    code = edit(code, "            if (tmp.is_empty(nt)) continue;", r"""            const auto before = tmp.nvals_of(nt);
            const auto found = by_symbol.find(nt);
            const auto counters = found == by_symbol.end() ? DeltaProfile{} : found->second;
            const auto record = [&](const char* status, cuBool_Index known,
                                    cuBool_Index after, std::uint64_t diff_ns) {
                std::fprintf(stderr, "CFRA_DELTA;%d;%s;%s;%u;%u;%u;%llu;%llu;%llu\n",
                    iter, nt.c_str(), status, before, known, after,
                    static_cast<unsigned long long>(counters.mxm_calls),
                    static_cast<unsigned long long>(counters.mxm_ns),
                    static_cast<unsigned long long>(diff_ns));
            };
            if (before == 0) {
                if (counters.mxm_calls != 0) record("empty", 0, 0, 0);
                continue;
            }""")
    code = edit(code, "            if (!t || !ma) continue;", """            if (!t || !ma) {
                record("absent", 0, 0, 0);
                continue;
            }
            const auto known = M.nvals_of(nt);""")
    code = edit(
        code, "            CB_CHECK(cuBool_Matrix_EWiseMulInverted(diff, t, ma, CUBOOL_HINT_NO));",
        """            const auto diff_started = std::chrono::steady_clock::now();
            CB_CHECK(cuBool_Matrix_EWiseMulInverted(diff, t, ma, CUBOOL_HINT_NO));
            const auto diff_ns = elapsed_ns(diff_started);""",
    )
    return edit(code, "            if (dnv == 0) continue;", """            record("measured", known, dnv, diff_ns);
            if (dnv == 0) continue;""")


def summarize(stderr):
    classes = {
        kind: dict(groups=0, candidates=0, known=0, kept=0, mxm_calls=0, mxm_ns=0, diff_ns=0)
        for kind in ("empty_product", "no_target", "empty_mask", "retained", "partial_overlap", "all_known")
    }
    for line in stderr.read_text().splitlines():
        if not line.startswith(MXM_PREFIX):
            continue
        _, _, symbol, status, candidates, known, kept, products, mxm_ns, diff_ns = line.split(";")
        candidates, known, kept, products, mxm_ns, diff_ns = map(
            int, (candidates, known, kept, products, mxm_ns, diff_ns),
        )
        if status == "empty":
            kind = "empty_product"
        elif status == "absent":
            kind = "no_target"
        elif status == "measured" and 0 <= kept <= candidates and candidates - kept <= known:
            if known == 0:
                kind = "empty_mask"
            elif kept == 0:
                kind = "all_known"
            else:
                kind = "retained" if kept == candidates else "partial_overlap"
        else:
            raise ValueError(f"Unexpected difference for {symbol}: {line}")
        values = classes[kind]
        for key, value in zip(values, (1, candidates, known, kept, products, mxm_ns, diff_ns)):
            values[key] += value
    return classes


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
    manifest = dict(
        source=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        release_sha256=sha256(BUILD / "cfra"),
        library_sha256=sha256(LIBRARY / "libcubool.so"),
    )
    relink = RUNNER["relink"]
    relink.__globals__.update(BUILD=BUILD, instrument=instrument)
    with TemporaryDirectory() as work, (out / "results.jsonl").open("x", buffering=1) as results:
        scratch = Path(work)
        binary = relink(ROOT, scratch / "instrumented", diagnostic=True)
        manifest["diagnostic_sha256"] = sha256(binary)
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        for graph in graphs:
            print(f"START {graph}", flush=True)
            graph_dir = scratch / graph
            graph_dir.mkdir()
            solver_args, expected, inputs = RUNNER["prepare"](graph, graph_dir, grammars[graph])
            folder = out / graph
            metrics = RUNNER["run"](binary, solver_args, folder, expected, export=graph in EXACT_GRAPHS,
                                    library_dir=LIBRARY)
            result = dict(graph=graph, metrics=metrics, inputs=inputs, classes=summarize(folder / "stderr"))
            if graph in EXACT_GRAPHS:
                result["export_sha256"] = sha256(folder / "pairs.bin")
            print(json.dumps(result), file=results)
            print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()

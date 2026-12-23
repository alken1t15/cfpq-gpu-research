"""Relink CFRA with a fixed CUDA library, then profile or compare start relations."""

import argparse
from bisect import bisect_right
import csv
import filecmp
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import time


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/flpq-all/6.0.0"
BUILD = ROOT / "build/gpu-cubool-checked-axes"
NVTX = Path("/opt/nvidia/nsight-systems/2026.1.3/target-linux-x64/nvtx/include")
IMPORTER = runpy.run_path(str(ROOT / "scripts/check-gpu-flpq-data.py"))
REFERENCE = ROOT / "data/flpq-all/name-push-support-relations/manifest.json"
PROFILE = ROOT / "experiments/2026-12-01-java-profile/profile-heavy-graphs.py"
SOURCES = ("main.cpp", "graph/graph.cpp", "incremental_algo/incremental_algo.cpp", "matrix_store/matrix_store.cpp")
LAZY_SOURCES = ("lazy_algo/lazy_algo.cpp", "lazy_algo/chunked_store.cpp")
EXPORT = r'''
    if (const char* path = std::getenv("CFRA_PAIRS")) {
        std::ofstream out(path, std::ios::binary);
        if (result.start_nvals != 0) {
            auto size = static_cast<cuBool_Index>(result.start_nvals);
            std::vector<cuBool_Index> rows(size), cols(size);
            CB_CHECK(cuBool_Matrix_ExtractPairs(M.get(grammar.start_symbol()), rows.data(), cols.data(), &size));
            if (size != result.start_nvals) throw std::runtime_error("Unexpected pair count");
            for (cuBool_Index i = 0; i < size; ++i) {
                if (i && (rows[i] < rows[i - 1] || (rows[i] == rows[i - 1] && cols[i] <= cols[i - 1])))
                    throw std::runtime_error("Relation is not sorted and unique");
                out.write(reinterpret_cast<const char*>(&rows[i]), sizeof(rows[i]));
                out.write(reinterpret_cast<const char*>(&cols[i]), sizeof(cols[i]));
            }
        }
        out.close();
        if (!out) throw std::runtime_error("Failed to export relation");
    }
'''


def insert_once(code, anchor, change):
    if code.count(anchor) != 1:
        raise ValueError(f"Unexpected instrumentation anchor: {anchor}")
    return code.replace(anchor, change)


def instrument(name, code, profile):
    if name in ("graph/graph.cpp", "matrix_store/matrix_store.cpp"):
        return code
    if name == "main.cpp":
        anchor = '        std::cout << "AnalysisTime: "'
        if profile:
            code = "#include <nvtx3/nvtx3.hpp>\n" + code
            code = insert_once(code, "        CflrResult result;", '''        CflrResult result;
        {
        const nvtx3::scoped_range solve{"CFRA solve"};''')
            code = insert_once(code, anchor, "        }\n" + anchor)
        return insert_once(code, anchor, r'''        std::cout << "Iterations: " << result.iterations << '\n'
                  << "StoredPairs: " << result.total_nvals << '\n';
''' + anchor)
    if name == "lazy_algo/lazy_algo.cpp":
        anchor = "        DM.clear();"
        return insert_once("#include <cstdio>\n" + code, anchor, r'''        size_t chunks = 0, largest = 0;
        for (const auto& symbol : grammar.nonterminals()) {
            const auto count = M.chunks(symbol).size();
            chunks += count;
            largest = std::max(largest, count);
        }
        std::fprintf(stderr, "CFRA_CHUNKS;%d;%zu;%zu\n", iter, chunks, largest);
''' + anchor)
    if name == "lazy_algo/chunked_store.cpp":
        anchor = "                cuBool_Matrix merged;"
        return insert_once("#include <nvtx3/nvtx3.hpp>\n" + code, anchor,
                           '                const nvtx3::scoped_range merge{"lazy merge"};\n' + anchor)
    anchor = "    result.elapsed_secs = elapsed;"
    code = insert_once(code, anchor, anchor + "\n" + EXPORT)
    code = "#include <cstdlib>\n#include <fstream>\n" + code
    if not profile:
        return code
    code = "#include <nvtx3/nvtx3.hpp>\n#include <cstdio>\n" + code
    add = "            CB_CHECK(cuBool_Matrix_EWiseAdd(merged, ma, dm, hints));"
    code = insert_once(code, add, '''            {
                const nvtx3::scoped_range range{nt.c_str()};
                const auto delta_size = DM.nvals_of(nt);
                if (uint64_t{old_nv} + delta_size >= 1000000) {
                    std::fprintf(stderr, "CFRA_MERGE;%d;%s;%u;%u\\n", iter, nt.c_str(), old_nv, delta_size);
                }
''' + add + "\n            }")
    return code


def mark_witness_phases(code):
    """Mark host submission intervals in the diagnostic build only."""
    first = "        bool rows_ready = false;"
    second = "        bool columns_ready = false;"
    end = "        finish_phase(tmp);"
    if code.count(end) != 2:
        raise ValueError("Unexpected phase boundaries")
    for anchor, name in ((first, "M x delta"), (second, "delta x M")):
        code = insert_once(code, anchor, f'        nvtxRangePushA("{name}");\n' + anchor)
    code = code.replace(end, end + "\n        nvtxRangePop();")
    if "plan_witnesses(" in code:
        for start, stop, name in (
                ("    auto witnesses = ", "    int iter = 0;", "witness plan"),
                ("        std::fill(skip.begin()", first, "witness probes")):
            if stop == first:
                stop = '        nvtxRangePushA("M x delta");'
            code = insert_once(code, start, f'    nvtxRangePushA("{name}");\n' + start)
            code = insert_once(code, stop, "    nvtxRangePop();\n" + stop)
    return code


def relink(tree, out, *, diagnostic=False, profile=False, build=BUILD, witness_phases=False):
    out.mkdir()
    cmake_dir = build / "CMakeFiles/cfra.dir"
    cfra = tree.resolve() / "src/cfra"
    flags = []
    for line in (cmake_dir / "flags.make").read_text().splitlines():
        if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    flags = ["-I" + str(cfra / flag.rsplit("/src/cfra/", 1)[1])
             if flag.startswith("-I") and "/src/cfra/" in flag else flag for flag in flags]
    if profile:
        flags.extend(["-I", str(NVTX)])
    source_root = cfra / "src"
    # CMake escapes $ORIGIN for the shell. Here the linker is invoked directly.
    link = [arg.replace(r"\$ORIGIN", "$ORIGIN") for arg in shlex.split((cmake_dir / "link.txt").read_text())]
    for name in SOURCES + (LAZY_SOURCES if profile else ()):
        original = source_root / name
        source = original
        if diagnostic:
            source = out / original.name
            code = instrument(name, original.read_text(), profile)
            if profile and witness_phases and name == "incremental_algo/incremental_algo.cpp":
                code = mark_witness_phases(code)
            source.write_text(code)
        obj = out / (original.stem + ".o")
        subprocess.run([link[0], "-I", str(source_root), "-I", str(original.parent), *flags,
                        "-c", str(source), "-o", str(obj)],
                       cwd=build, check=True, timeout=180)
        link[link.index(f"CMakeFiles/cfra.dir/src/{name}.o")] = str(obj)
    binary = out / "cfra"
    link[link.index("-o") + 1] = str(binary)
    subprocess.run(link, cwd=build, check=True, timeout=180)
    (out / "cuBool").symlink_to(build / "cuBool", target_is_directory=True)
    return binary


def prepare(graph, directory, grammar=None):
    with (DATA / "reachable_pairs.csv").open(encoding="utf-8-sig", newline="") as catalog:
        cases = {row["grammar"]: int(row["num_reachable_pairs"]) for row in csv.DictReader(catalog)
                 if row["graph"] == graph and row["query_class"] == "cfpq" and row["num_reachable_pairs"]}
    grammar = grammar or {"jsonpath": "name_resolution.cnf", "jiaozi": "name_resolution.cnf",
                          "arch": "c_alias.cnf", "apache": "c_alias.cnf"}.get(graph, "java_points_to.cnf")
    graph_path, grammars = IMPORTER["prepare"](DATA / "graph" / f"{graph}.tar.gz", graph, {grammar}, directory)
    args = ["--graph", str(graph_path), "--grammar", str(grammars[grammar])]
    digest = IMPORTER["sha256"]
    return args, cases[grammar], {path.name: digest(path) for path in (graph_path, grammars[grammar])}


def run(binary, args, folder, expected, *, export=False, profiler=(), algo="incremental", library_dir=None):
    folder.mkdir(parents=True)
    relation = folder / "pairs.bin"
    lib = library_dir if library_dir is not None else BUILD / "cuBool/cubool"
    env = dict(os.environ, LD_LIBRARY_PATH=str(lib))
    for variable in ("LD_PRELOAD", "CFRA_PAIRS"):
        env.pop(variable, None)
    if export:
        env["CFRA_PAIRS"] = str(relation)
    command = ["/usr/bin/time", "-v", "-o", str(folder / "time.txt"), *profiler,
               str(binary), *args, "--algo", algo]
    (folder / "command.json").write_text(json.dumps(command) + "\n")
    started = time.monotonic()
    with (folder / "stdout").open("wb") as stdout, (folder / "stderr").open("wb") as stderr:
        subprocess.run(command, env=env, stdout=stdout, stderr=stderr, check=True, timeout=1200)
    wall = time.monotonic() - started
    output = (folder / "stdout").read_text()
    found = dict(re.findall(r"^(AnalysisTime|#SEdges|Iterations|StoredPairs): ([.0-9]+)$", output, re.MULTILINE))
    if int(found["#SEdges"]) != expected or (export and relation.stat().st_size != expected * 8):
        raise ValueError(f"Unexpected result in {folder}")
    report = dict(pairs=expected, analysis_seconds=float(found["AnalysisTime"]), wall_seconds=wall)
    for key in ("Iterations", "StoredPairs"):
        if key in found:
            report[key.lower()] = int(found[key])
    match = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", (folder / "time.txt").read_text())
    if match:
        report["peak_rss_kib"] = int(match[1])
    return report


def trace_metrics(folder):
    database = folder / "cuda.sqlite"
    summary = {}
    for line in (folder / "stderr").read_text(errors="replace").splitlines():
        if line.startswith("CUBOOL;"):
            _, operation, calls, duration = line.split(";")
            summary.setdefault("matrix_api", {})[operation] = dict(calls=int(calls), ns=int(duration))
        elif line.startswith("CFRA_MERGE;"):
            _, iteration, symbol, retained, delta = line.split(";")
            summary.setdefault("large_merges", []).append([int(iteration), symbol, int(retained), int(delta)])
        elif line.startswith("CFRA_CHUNKS;"):
            summary.setdefault("chunks", []).append([int(value) for value in line.split(";")[1:]])
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
        tables = {name for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        ranges = db.execute("""
            SELECT COALESCE(n.text,s.value), n.start, n.end FROM NVTX_EVENTS n
            LEFT JOIN StringIds s ON s.id=n.textId
            WHERE n.end IS NOT NULL AND COALESCE(n.text,s.value) IS NOT NULL
        """).fetchall()
        start, end = next((start, end) for name, start, end in ranges if name == "CFRA solve")
        intervals = []
        for kind in ("KERNEL", "MEMCPY", "MEMSET"):
            table = f"CUPTI_ACTIVITY_KIND_{kind}"
            if table in tables:
                intervals.extend(db.execute(f"SELECT max(start,?), min(end,?) FROM {table} WHERE end>? AND start<?",
                                            (start, end, start, end)))
        union_ns = runpy.run_path(str(ROOT / "scripts/summarize-cuda-trace.py"))["union_ns"]
        active = union_ns(sorted(intervals))
        summary.update(solve_nvtx_ns=end - start, gpu_active_ns=active, gpu_no_recorded_activity_ns=end - start - active)
        grouped = {}
        for name, begin, finish in ranges:
            if name == "CFRA solve" or begin < start or finish > end:
                continue
            group = grouped.setdefault(name, dict(calls=0, ns=0))
            group["calls"] += 1
            group["ns"] += finish - begin
        summary["nvtx_host"] = grouped
        merge_ranges = sorted((begin, finish, name) for name, begin, finish in ranges
                              if name in grouped)
        starts = [begin for begin, _, _ in merge_ranges]
        merge_kernels = {}
        for launch, duration in db.execute("""
            SELECT r.start, k.end-k.start FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName
            JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId=k.correlationId
            WHERE s.value LIKE '%SpDisjointMergeFunctor%'
        """):
            index = bisect_right(starts, launch) - 1
            name = "outside NVTX merge"
            if index >= 0 and launch < merge_ranges[index][1]:
                name = merge_ranges[index][2]
            group = merge_kernels.setdefault(name, dict(calls=0, ns=0))
            group["calls"] += 1
            group["ns"] += duration
        summary["disjoint_merge_kernels_by_nvtx"] = merge_kernels
        summary["memory_and_sync_api"] = {name: dict(calls=calls, ns=duration) for name, calls, duration in db.execute("""
            SELECT s.value, count(*),sum(r.end-r.start) FROM CUPTI_ACTIVITY_KIND_RUNTIME r
            JOIN StringIds s ON s.id=r.nameId
            WHERE s.value GLOB '*Synchronize*' OR s.value GLOB '*Malloc*' OR s.value GLOB '*Free*'
            GROUP BY s.value
        """)}
        if "CUDA_GPU_MEMORY_USAGE_EVENTS" in tables:
            current, peak = 0, 0
            for name, count in db.execute("""
                SELECT coalesce(e.label,e.name), m.bytes FROM CUDA_GPU_MEMORY_USAGE_EVENTS m
                JOIN ENUM_CUDA_DEV_MEM_EVENT_OPER e ON e.id=m.memoryOperationType
                JOIN ENUM_CUDA_MEM_KIND k ON k.id=m.memKind
                WHERE k.name = 'CUDA_MEMOPR_MEMORY_KIND_DEVICE'
                ORDER BY m.start,m.rowid
            """):
                event = name.lower()
                if "free" in event or "dealloc" in event or "release" in event:
                    current -= count
                elif "alloc" in event:
                    current += count
                    peak = max(peak, current)
            if peak and current == 0:
                summary["peak_tracked_cuda_bytes"] = peak
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("build", "compare", "profile", "catalog"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=ROOT.parent / "cubool-name-push-support-src")
    parser.add_argument("--pairs", type=int, default=2)
    parser.add_argument("--baseline-first", action="store_true", help="Start paired comparisons with the baseline")
    parser.add_argument("--graphs", nargs="+", default=["jsonpath", "jiaozi", "avrora"])
    parser.add_argument("--algo", choices=("base", "incremental", "lazy"), default="incremental")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--baseline-only", action="store_true", help="Profile baseline sources only")
    selection.add_argument("--candidate-only", action="store_true", help="Profile candidate sources only")
    parser.add_argument("--binary", type=Path, help="Use this existing executable in catalog mode")
    parser.add_argument("--library-dir", type=Path, help="Load libcubool.so from this directory")
    parser.add_argument("--baseline-library-dir", type=Path, help="Override the library for the baseline")
    args = parser.parse_args()
    if args.baseline_library_dir and (args.mode not in ("compare", "profile") or args.candidate_only):
        parser.error("--baseline-library-dir requires a baseline in compare or profile mode")
    if args.mode == "compare" and (args.algo != "incremental" or args.pairs < 1):
        parser.error("compare requires the incremental algorithm and a positive pair count")
    if args.mode == "catalog" and not args.binary:
        parser.error("catalog requires --binary")
    if args.library_dir is not None and args.mode == "build":
        parser.error("--library-dir requires catalog, compare or profile mode")
    out = args.out.resolve()
    manifest = json.loads(REFERENCE.read_text())
    for path, digest in manifest["builds"]["trial"].items():
        if IMPORTER["sha256"](ROOT / path) != digest:
            raise ValueError(f"Baseline hash mismatch: {path}")
    if args.mode == "build":
        relink(ROOT, out)
        return
    out.mkdir()
    if args.mode == "catalog":
        case_file = PROFILE.with_name("store-filter-cases.csv")
        baseline_catalog = DATA.parent / "name-push-support-catalog"
        binary = args.binary.resolve(strict=True)
        library_dir = (args.library_dir or BUILD / "cuBool/cubool").resolve(strict=True)
        library = library_dir / "libcubool.so"
        (out / "manifest.json").write_text(json.dumps({
            "binary": str(binary), "executable": IMPORTER["sha256"](binary),
            "library_path": str(library), "library": IMPORTER["sha256"](library), "algo": args.algo,
        }, indent=2) + "\n")
        with case_file.open(newline="") as selection, (out / "results.jsonl").open("w", buffering=1) as results:
            for case in csv.DictReader(selection):
                graph, grammar = case["graph"], case["grammar"]
                print(f"START {graph} {args.algo}", flush=True)
                with TemporaryDirectory() as work:
                    solver_args, expected, inputs = prepare(graph, Path(work), grammar)
                    prior = json.loads((baseline_catalog / f"inputs-{graph}.json").read_text())
                    if prior != inputs:
                        raise ValueError(f"Input mismatch for {graph}")
                    metrics = run(binary, solver_args, out / graph, expected, algo=args.algo, library_dir=library_dir)
                result = dict(graph=graph, grammar=grammar, inputs=inputs, **metrics)
                print(json.dumps(result), file=results)
                print(json.dumps(result), flush=True)
        return
    with TemporaryDirectory() as work:
        scratch = Path(work)
        profile = args.mode == "profile"
        trees = {"baseline": args.baseline.resolve(), "candidate": ROOT}
        if args.baseline_only or args.candidate_only:
            if not profile:
                parser.error("Single-variant selection requires profile")
            trees.pop("candidate" if args.baseline_only else "baseline")
        binaries = {}
        for name, tree in trees.items():
            previous = next((binary for variant, binary in binaries.items() if trees[variant] == tree), None)
            binaries[name] = previous or relink(tree, scratch / name, diagnostic=True, profile=profile)
        sources = {name: subprocess.check_output(["git", "-C", str(tree), "rev-parse", "HEAD"],
                                                  text=True).strip() for name, tree in trees.items()}
        library_dir = (args.library_dir or BUILD / "cuBool/cubool").resolve(strict=True)
        library = library_dir / "libcubool.so"
        library_dirs = dict.fromkeys(binaries, library_dir)
        if args.baseline_library_dir:
            library_dirs["baseline"] = args.baseline_library_dir.resolve(strict=True)
        for name, binary in binaries.items():
            env = dict(os.environ, LD_LIBRARY_PATH=str(library_dirs[name]))
            env.pop("LD_PRELOAD", None)
            resolved = subprocess.check_output(["ldd", str(binary)], env=env, text=True)
            if f"libcubool.so => {library_dirs[name] / 'libcubool.so'} " not in resolved:
                raise ValueError(f"Unexpected cuBool resolution: {resolved}")
        manifest = dict(sources=sources, library=IMPORTER["sha256"](library), library_path=str(library),
                        executables={name: IMPORTER["sha256"](binary) for name, binary in binaries.items()})
        if args.baseline_library_dir:
            baseline_library = library_dirs["baseline"] / "libcubool.so"
            manifest.update(baseline_library=IMPORTER["sha256"](baseline_library),
                            baseline_library_path=str(baseline_library))
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        if profile:
            timer = out / "cubool-timer.so"
            subprocess.run(["gcc-13", "-O2", "-shared", "-fPIC", "-I",
                            str(ROOT / "src/cfra/cuBool/cubool/include"),
                            str(PROFILE.with_name("cubool-timer.c")), "-ldl", "-o", str(timer)], check=True)
            summarize = runpy.run_path(str(PROFILE))["summarize"]
        with (out / "results.jsonl").open("w", buffering=1) as results:
            for graph in args.graphs:
                directory = scratch / graph
                directory.mkdir()
                solver_args, expected, inputs = prepare(graph, directory)
                for index in range(1 if profile else args.pairs):
                    order = list(binaries)
                    if (index + (args.baseline_first and not profile)) % 2 == 0:
                        order.reverse()
                    metrics, files = {}, {}
                    for name in order:
                        folder = out / graph / f"{index + 1}-{name}"
                        print(f"START {graph} {index + 1} {name}", flush=True)
                        tracer = ()
                        if profile:
                            tracer = ("nsys", "profile", "--trace=cuda,nvtx", "--sample=none", "--cpuctxsw=none",
                                      "--cuda-memory-usage=true", "--export=sqlite", f"--output={folder / 'cuda'}",
                                      f"--env-var=LD_PRELOAD={timer}")
                        metrics[name] = run(binaries[name], solver_args, folder, expected, export=not profile,
                                            profiler=tracer, algo=args.algo, library_dir=library_dirs[name])
                        if profile:
                            trace = summarize(folder / "cuda.sqlite")
                            trace.update(trace_metrics(folder))
                            (folder / "trace.json").write_text(json.dumps(trace, indent=2) + "\n")
                        files[name] = folder / "pairs.bin"
                    result = dict(graph=graph, pair=index + 1, inputs=inputs, order=order, variants=metrics)
                    if not profile:
                        result["equal"] = filecmp.cmp(files["baseline"], files["candidate"], shallow=False)
                        if not result["equal"]:
                            raise ValueError(f"Different relations on {graph}")
                    print(json.dumps(result), file=results)
                    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()

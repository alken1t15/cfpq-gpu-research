"""Join release catalog timings with operation-level CUDA trace summaries."""
import argparse
import csv
import json
import sqlite3
from collections import Counter
from pathlib import Path


def product_classes(database):
    with sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True) as db:
        rows = db.execute("""
            SELECT s.value, k.end-k.start
            FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
            WHERE s.value LIKE 'void nsparse::util::detail::kernel_call_impl<nsparse::count_nz_functor_t%'
               OR s.value LIKE 'void nsparse::count_nz_%'
               OR s.value LIKE 'void nsparse::count_unique_global_row%'
            ORDER BY k.start
        """)
        counts = Counter(empty=0, short_only=0, larger=0)
        estimate_ns = Counter(empty=0, short_only=0, larger=0)
        kind = None
        estimate_duration = 0
        for name, duration in rows:
            if name.startswith("void nsparse::util::detail::kernel_call_impl<"):
                if kind is not None:
                    counts[kind] += 1
                    estimate_ns[kind] += estimate_duration
                estimate_duration = duration
                kind = "empty"
            elif kind is None:
                raise ValueError(f"{database}: count kernel before row estimate")
            elif name.startswith("void nsparse::count_nz_pwarp_row"):
                if kind == "empty":
                    kind = "short_only"
            else:
                kind = "larger"
        if kind is not None:
            counts[kind] += 1
            estimate_ns[kind] += estimate_duration
        return dict(counts), dict(estimate_ns)


def merged_intervals(intervals):
    start = end = None
    for next_start, next_end in intervals:
        if end is None or next_start > end:
            if end is not None:
                yield start, end
            start, end = next_start, next_end
        else:
            end = max(end, next_end)
    if end is not None:
        yield start, end


def disjoint_union_timing(database):
    with sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True) as db:
        frees = list(merged_intervals(db.execute("""
            SELECT r.start,r.end FROM CUPTI_ACTIVITY_KIND_RUNTIME r
            JOIN StringIds s ON s.id=r.nameId
            WHERE s.value = 'cudaFree' OR s.value GLOB 'cudaFree_v*'
            ORDER BY r.start
        """)))
        merges = list(merged_intervals(db.execute("""
            SELECT k.start,k.end FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName
            WHERE s.value LIKE '%SpDisjointMergeFunctor%'
            ORDER BY k.start
        """)))
    i = j = intersection = 0
    while i < len(frees) and j < len(merges):
        begin_free, end_free = frees[i]
        begin_merge, end_merge = merges[j]
        intersection += max(0, min(end_free, end_merge) - max(begin_free, begin_merge))
        if end_free < end_merge:
            i += 1
        else:
            j += 1
    return dict(kernel_ns=sum(end - start for start, end in merges), within_free_ns=intersection)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_root", type=Path)
    parser.add_argument("benchmark", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with (args.benchmark / "comparison.csv").open(newline="") as stream:
        timings = list(csv.DictReader(stream))
    benchmark_build = json.loads((args.benchmark / "gpu/manifest.json").read_text())["sha256"]
    reports = []
    for timing in timings:
        graph, grammar = timing["graph"], timing["grammar"]
        folder = args.trace_root / graph
        summary = json.loads((folder / "summary.json").read_text())
        inputs = json.loads((args.benchmark / "gpu" / f"inputs-{graph}.json").read_text())
        if summary["inputs"] != inputs or summary["builds"] != benchmark_build:
            raise ValueError(f"Trace and benchmark provenance differ on {graph}")
        if summary["grammar"] != grammar or summary["actual"] != summary["expected"]:
            raise ValueError(f"Unexpected query or answer on {graph}")
        database = folder / "cuda.sqlite"
        classes, estimate_ns = product_classes(database)
        if sum(classes.values()) != summary["matrix_api"]["cuBool_MxM"]["calls"]:
            raise ValueError(f"Estimates and MxM calls differ on {graph}: {classes}")
        reports.append(dict(graph=graph, grammar=grammar, pairs=summary["actual"],
                            builds=benchmark_build, inputs=inputs,
                            gpu_wall_median=float(timing["gpu_median_wall_seconds"]),
                            cpu_wall_median=float(timing["cpu_median_wall_seconds"])
                            if timing["cpu_median_wall_seconds"] else None,
                            traced_analysis_seconds=summary["traced_analysis_seconds"],
                            product_classes=classes, estimate_ns=estimate_ns,
                            disjoint_union=disjoint_union_timing(database),
                            matrix_api=summary["matrix_api"], runtime_api=summary["runtime_api"],
                            activity=summary["activity"], copy_totals=summary["copy_totals"],
                            top_kernels=summary["kernels"][:5]))
    args.output.write_text("".join(json.dumps(report) + "\n" for report in reports))


if __name__ == "__main__":
    main()

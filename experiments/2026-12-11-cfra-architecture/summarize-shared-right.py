"""Verify paired input hashes and summarize times, or select graphs to repeat."""
import argparse
import json
from pathlib import Path
from statistics import median


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--slow", action="store_true")
    args = parser.parse_args()
    reference = {
        row["graph"]: row["inputs"] for row in map(json.loads, Path(__file__).with_name(
            "cuda-sparse-left-mxm-workspace-paired.jsonl").read_text().splitlines())
    }
    data = {}
    for path in args.results:
        for record in map(json.loads, path.read_text().splitlines()):
            graph = record["graph"]
            if reference[graph] != record["inputs"]:
                raise ValueError(f"Different inputs for {graph}")
            variants = record["variants"]
            for key in ("pairs", "storedpairs", "iterations"):
                if variants["baseline"].get(key) != variants["candidate"].get(key):
                    raise ValueError(f"Different {key} for {graph} in pair {record['pair']}")
            data.setdefault(graph, []).append(variants)
    totals = [0.0] * 4
    slow = []
    if not args.slow:
        print("| Граф | Пар запусков | AnalysisTime база, с | Кандидат, с | Δ | Процесс база, с | Кандидат, с |")
        print("|---|---:|---:|---:|---:|---:|---:|")
    for graph, pairs in data.items():
        timings = [
            median(pair[variant][metric] for pair in pairs)
            for metric in ("analysis_seconds", "wall_seconds") for variant in ("baseline", "candidate")
        ]
        before, after, wall_before, wall_after = timings
        if after - before >= max(0.05, 0.05 * before) or wall_after - wall_before >= max(0.05, 0.05 * wall_before):
            slow.append(graph)
        if not args.slow:
            print(f"| {graph} | {len(pairs)} | {before:.3f} | {after:.3f} | {after / before - 1:+.2%} "
                  f"| {wall_before:.3f} | {wall_after:.3f} |")
            if graph != "gson":
                totals = [total + duration for total, duration in zip(totals, timings)]
    if args.slow:
        print(" ".join(slow))
    elif any(graph != "gson" for graph in data):
        before, after, wall_before, wall_after = totals
        print(f"| Сумма без gson | | {before:.3f} | {after:.3f} | {after / before - 1:+.2%} "
              f"| {wall_before:.3f} | {wall_after:.3f} |")


if __name__ == "__main__":
    main()

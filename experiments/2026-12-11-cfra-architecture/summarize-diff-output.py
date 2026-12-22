"""Summarize two complete paired runs, balancing order separately on every graph."""
from pathlib import Path
import argparse
import csv
import runpy
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
helpers = runpy.run_path(str(HERE / "summarize-bitmap.py"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    first, second = [helpers["read"](p) for p in (args.first, args.second)]
    refs = helpers["REFS"]
    if first.keys() != refs.keys() or second.keys() != refs.keys():
        raise ValueError("Both runs must cover the entire catalog")
    for graph in first:
        for i in range(1, 6):
            if first[graph]["base", i]["position"] == second[graph]["base", i]["position"]:
                raise ValueError(f"{graph}: repeated order in pair {i}")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["subset", "graphs", "base_s", "new_s", "saved_pct", "first_saved_s",
                     "second_saved_s", "base_wall_s", "new_wall_s", "faster_graphs",
                     "faster_both", "slower_both", "paired_sum_sd_s"])
    groups = {"all": list(first), "outside_java": [g for g in first if refs[g]["category"] != "java_points_to"],
              "without_jackson": [g for g in first if g != "jackson"]}
    for g in first:
        groups.setdefault(refs[g]["category"], []).append(g)
    for label, graphs in groups.items():
        def totals(batch, version, metric):
            return [sum(batch[g][version, i][metric] for g in graphs) for i in range(1, 6)]

        def average(version, metric):
            return mean(totals(first, version, metric) + totals(second, version, metric))

        def saved(raw, graph):
            return helpers["summarize"](graph, [raw[graph]])["saved"]

        a, b = [average(v, "solver_seconds") for v in ("base", "new")]
        wall = [average(v, "wall_seconds") for v in ("base", "new")]
        gains = [[x-y for x, y in zip(totals(batch, "base", "solver_seconds"),
                                     totals(batch, "new", "solver_seconds"))] for batch in (first, second)]
        per_graph = [(saved(first, g), saved(second, g)) for g in graphs]
        counts = [sum(x+y > 0 for x, y in per_graph), sum(min(x, y) > 0 for x, y in per_graph),
                  sum(max(x, y) < 0 for x, y in per_graph)]
        metrics = [a, b, 100*(a-b)/a, *map(mean, gains), *wall]
        writer.writerow([label, len(graphs), *(f"{v:.9f}" for v in metrics), *counts,
                         f"{stdev(gains[0]+gains[1]):.9f}"])


if __name__ == "__main__":
    main()

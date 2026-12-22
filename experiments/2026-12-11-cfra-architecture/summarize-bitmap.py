"""Summarize complete matched runs. Select every slowdown for a reversed-order check."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
REFS = {r["graph"]: r for r in map(json.loads, (HERE / "cpu-solver-five.jsonl").read_text().splitlines())}


def read(path):
    groups = {}
    for row in map(json.loads, path.read_text().splitlines()):
        name, version, n = row["graph"], row["version"], row["repeat"]
        key = version, n
        data = groups.setdefault(name, {})
        if (key in data or not row["reference_match"] or row["pairs"] != REFS[name]["expected"]
                or row["timeout"] or row["exit_code"] != 0 or row["solver_seconds"] <= 0):
            raise ValueError(row)
        data[key] = row
    for name, data in groups.items():
        if len(data) != 10:
            raise ValueError(name)
        for n in range(1, 6):
            if {data[v, n]["position"] for v in ("base", "new")} != {1, 2}:
                raise ValueError(name)
            if n > 1 and data["base", n]["position"] == data["base", n-1]["position"]:
                raise ValueError(name)
    return groups


def summarize(name, series):
    result = dict(graph=name, category=REFS[name]["category"], pairs=REFS[name]["expected"],
                  runs_per_version=5 * len(series))
    for v in ("base", "new"):
        rows = [data[v, n] for data in series for n in range(1, 6)]
        solve = [x["solver_seconds"] for x in rows]
        result[v] = mean(solve)
        result[v + "_sd"] = stdev(solve)
        result[v + "_wall"] = mean(x["wall_seconds"] for x in rows)
    result["saved"] = result["base"] - result["new"]
    result["saved_pct"] = 100 * result["saved"] / result["base"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("--repeat", type=Path)
    parser.add_argument("--select", action="store_true")
    args = parser.parse_args()
    first = read(args.first)
    if first.keys() != REFS.keys():
        raise ValueError("Incomplete catalog")
    extra = read(args.repeat) if args.repeat else {}
    if args.select:
        print(" ".join(n for n, data in first.items() if summarize(n, [data])["saved"] < 0))
        return
    for name, data in extra.items():
        if data["base", 1]["position"] == first[name]["base", 1]["position"]:
            raise ValueError(f"{name}: repeat should begin in the opposite order")
    rows = [summarize(n, [d, extra[n]] if n in extra else [d]) for n, d in first.items()]
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f"{v:.9f}" if isinstance(v, float) else v for k, v in row.items()})


if __name__ == "__main__":
    main()

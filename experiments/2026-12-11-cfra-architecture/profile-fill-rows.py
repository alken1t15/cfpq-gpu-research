"""Both versions use the existing width dispatch. Check both against the same diagnostics."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
analyze = runpy.run_path(str(HERE / "profile-diff-width.py"))["analyze"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    sizes = defaultdict(list)
    with (HERE / "diff-width-rows.csv").open() as stream:
        for row in csv.DictReader(stream):
            sizes[row["graph"]].append(row)
    probe = {r["graph"]: r for r in map(json.loads, (HERE / "fill-rows-probe.jsonl").read_text().splitlines())}
    counts = {}
    for row in map(json.loads, (args.work / "api.jsonl").read_text().splitlines()):
        graph, version = row["graph"], row["version"]
        path = args.work / "profiles" / graph / version / "cuda.sqlite"
        result = analyze(path, sizes[graph], "new")
        fill = sum(n for k, n in result["calls"].items() if k.startswith("fill_"))
        if result["sqlite_sha256"] != row["sqlite_sha256"] or fill != probe[graph]["fill_calls"]:
            raise ValueError(graph)
        if counts.setdefault(graph, result["calls"]) != result["calls"]:
            raise ValueError((graph, "dispatch changed"))
        print(json.dumps(dict(graph=graph, version=version, **result)))


if __name__ == "__main__":
    main()

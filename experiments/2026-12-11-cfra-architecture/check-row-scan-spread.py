"""Pairwise differences and sensitivity of catalog totals to each graph."""
import argparse
import json
from pathlib import Path
from statistics import median


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    rows = [json.loads(line) for path in args.files for line in path.read_text().splitlines()]
    names = {r["graph"] for r in rows} - {"gson"}
    if len(names) != 16:
        raise ValueError("Expected 16 primary tasks")
    for key in ("analysis_seconds", "wall_seconds"):
        changes = {}
        pairs = []
        for graph in sorted(names):
            times = [(r["variants"]["baseline"][key], r["variants"]["candidate"][key])
                     for r in rows if r["graph"] == graph]
            pairs.extend(times)
            changes[graph] = median(x for x, _ in times) - median(y for _, y in times)
        gain = sum(changes.values())
        print(json.dumps(dict(metric=key, pairs=len(pairs), wins=sum(y < x for x, y in pairs),
                              median_paired_change=median(y / x - 1 for x, y in pairs),
                              median_paired_seconds=median(y - x for x, y in pairs),
                              gain=gain, gain_without_one={g: gain - delta for g, delta in changes.items()})))


if __name__ == "__main__":
    main()

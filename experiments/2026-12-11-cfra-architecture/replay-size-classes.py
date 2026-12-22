"""Model fixed-size buckets on the original sequence of allocation requests."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
replay = runpy.run_path(str(HERE / "replay-block-budget.py"))["replay"]
CAP = 16 << 20


def simulate(events, step):
    rounded = [(op, ptr, (n + step - 1) // step * step if n <= CAP else n) for op, ptr, n in events]
    return replay(rounded, CAP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["graph", "step_bytes", "requests", "hits", "misses", "peak_bytes", "peak_cached_bytes"])
    for row in map(json.loads, (HERE / "block-budget-replay.jsonl").read_text().splitlines()):
        graph = row["graph"]
        path = args.work / "probe" / (graph + ".err")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["trace_sha256"]:
            raise ValueError(graph)
        events = [(op, key, int(n)) for op, key, n in map(str.split, path.read_text().splitlines())]
        for step in (1, 256, 4096, 65536, 262144):
            result = simulate(events, step)
            if step == 1 and result != row["limits_mib"]["16"]:
                raise ValueError(graph)
            writer.writerow([graph, step, result["allocations"], result["hits"], result["misses"],
                             result["peak_bytes"], result["peak_cached_bytes"]])


if __name__ == "__main__":
    main()

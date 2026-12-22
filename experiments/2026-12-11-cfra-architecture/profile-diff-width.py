"""Match per-launch CSR diagnostics to cuBool difference kernels in Nsight Systems."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys


def analyze(path, rows, version):
    calls, ns = Counter(), Counter()
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        launches = list(db.execute("""
            SELECT s.value, k.end-k.start FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName
            WHERE s.value LIKE '%SpVectorEWiseMultInverted%' ORDER BY k.start
        """))
    if len(launches) != len(rows):
        raise ValueError((path, len(launches), len(rows)))
    for i, ((kernel, duration), row) in enumerate(zip(launches, rows), 1):
        match = re.search(r"launch<\(bool\)([01]), \(bool\)([01])(?:, (?:\(unsigned int\))?(4|32)[uU]?)?>", kernel)
        width = "32" if int(row["left_nnz"]) >= 4 * int(row["rows"]) else "4"
        expected = (row["fill"], row["removed"], width if version == "new" else None)
        if not match or match.groups() != expected or int(row["launch"]) != i:
            raise ValueError((path, i, expected, kernel))
        phase = "fill" if row["fill"] == "1" else ("removed" if row["removed"] == "1" else "count")
        # For base, bucket the four-lane kernels by the candidate's decision.
        key = phase + "_" + width
        calls[key] += 1
        ns[key] += duration
    return dict(calls=calls, durations_ns=ns, kernel_ns=sum(ns.values()),
                sqlite_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def export_sizes(folder):
    expected = {r["graph"]: r["expected"] for r in map(json.loads,
                Path(__file__).with_name("cpu-solver-five.jsonl").read_text().splitlines())}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["graph", "launch", "rows", "left_nnz", "right_nnz", "fill", "removed",
                     "left_nnz_rows_ge32", "left_nnz_nonempty_right"])
    for path in sorted(folder.glob("*.err")):
        graph = path.stem
        if f"#SEdges: {expected[graph]}" not in path.with_suffix(".out").read_text().splitlines():
            raise ValueError(graph)
        previous = None
        lines = (line for line in path.read_text().splitlines() if line.startswith("DIFF "))
        for i, line in enumerate(lines, 1):
            values = list(map(int, line.split()[1:]))
            rows, left, right, fill, removed, wide, searched = values
            if wide > left or searched > left or (fill and previous != (rows, left, right)):
                raise ValueError((path, i, values))
            previous = None if fill else (rows, left, right)
            writer.writerow([graph, i, *values])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--sizes", action="store_true", help="Export diagnostic launch sizes as CSV")
    args = parser.parse_args()
    if args.sizes:
        export_sizes(args.work / "stats")
        return
    with Path(__file__).with_name("diff-width-rows.csv").open() as stream:
        sizes = list(csv.DictReader(stream))
    for record in map(json.loads, (args.work / "profiles.jsonl").read_text().splitlines()):
        graph, version = record["graph"], record["version"]
        rows = [r for r in sizes if r["graph"] == graph]
        path = args.work / "profiles" / graph / version / "cuda.sqlite"
        result = analyze(path, rows, version)
        print(json.dumps(dict(graph=graph, version=version, **result)))


if __name__ == "__main__":
    main()

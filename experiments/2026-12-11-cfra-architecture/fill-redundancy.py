"""Estimate redundant membership searches in cuBool difference output rows."""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent


def read_totals(trace):
    totals = Counter()
    count = 0
    for line in trace.read_text().splitlines():
        if not line.startswith("FILL "):
            raise ValueError(f"{trace}: {line[:100]}")
        rows, left, right, lanes, searched, empty, unchanged = map(int, line.split()[1:])
        if not (0 <= empty + unchanged <= searched <= left and lanes == (32 if left >= 4 * rows else 4)):
            raise ValueError(line)
        count += 1
        totals.update(entries=left, searched=searched, dropped_row=empty, unchanged_row=unchanged)
    return count, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("baseline", type=Path)
    args = parser.parse_args()
    with (HERE / "diff-width-rows.csv").open() as src:
        sizes = defaultdict(list)
        for row in csv.DictReader(src):
            if row["fill"] == "1":
                sizes[row["graph"]].append([int(row[k]) for k in ("rows", "left_nnz", "right_nnz")])
    refs = {r["graph"]: r for r in map(json.loads, (HERE / "cpu-solver-five.jsonl").read_text().splitlines())}
    hashes = {r["graph"]: r["sqlite_sha256"] for r in map(json.loads, (args.baseline / "api.jsonl").read_text().splitlines())
              if r["version"] == "new"}
    for graph, digest in hashes.items():
        path = args.work / "probe" / (graph + ".err")
        case = args.work / "inputs" / graph / "cfg" / graph / "case.csv"
        with case.open() as stream:
            (edges, rules, expected), = csv.reader(stream)
        if (hashlib.sha256(Path(edges).read_bytes()).hexdigest() != refs[graph]["cfg_bench_graph"]
                or hashlib.sha256(Path(rules).read_bytes()).hexdigest() != refs[graph]["grammar_sha256"]
                or int(expected) != refs[graph]["expected"]):
            raise ValueError(graph)
        n, totals = read_totals(path)
        desc = [list(map(int, row.split()[1:4])) for row in path.read_text().splitlines()]
        if desc != sizes[graph]:
            raise ValueError(f"{graph}: calls disagree with previous diagnostics")
        dbpath = args.baseline / "profiles" / graph / "new/cuda.sqlite"
        if digest != hashlib.sha256(dbpath.read_bytes()).hexdigest():
            raise ValueError("unexpected baseline")
        with sqlite3.connect(dbpath.resolve().as_uri() + "?mode=ro", uri=True) as db:
            calls, ns = db.execute("""
                SELECT count(*), coalesce(sum(end-start), 0)
                FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
                WHERE s.value LIKE '%SpVectorEWiseMultInverted%launch<(bool)1,%'
            """).fetchone()
        if n != calls:
            raise ValueError((graph, n, calls))
        print(json.dumps(dict(graph=graph, fill_calls=n, **totals, baseline_fill_ns=ns,
                              log_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                              baseline_trace_sha256=digest)))


if __name__ == "__main__":
    main()

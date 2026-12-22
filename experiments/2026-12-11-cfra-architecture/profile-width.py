"""Cross-check disjoint-union GPU dispatches against independently collected CSR sizes."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent


def kernels(path):
    counts, ns = Counter(), Counter()
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for name, calls, duration in db.execute("""
            SELECT s.value, count(*), sum(k.end-k.start) FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName WHERE s.value LIKE '%SpDisjointMergeFunctor%'
            GROUP BY s.value
        """):
            group = re.search(r"mergeRows<[^>]*?\b(4|32)(?:u|U)?>", name)
            if group:
                key = group[1]
            elif "operator ()" in name:
                key = "baseline"
            else:
                raise ValueError(name)
            counts[key] += calls
            ns[key] += duration
    return dict(calls=counts, durations_ns=ns, kernel_ns=sum(ns.values()),
                sqlite_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    counts = Counter()
    wide = Counter()
    with (HERE / "width-rows.csv").open() as src:
        for row in csv.DictReader(src):
            graph = row["graph"]
            counts[graph] += 1
            wide[graph] += int(row["left_nnz"]) + int(row["delta_nnz"]) >= 32 * int(row["rows"])
    for row in map(json.loads, (args.work / "profiles.jsonl").read_text().splitlines()):
        graph, version = row["graph"], row["version"]
        stats = kernels(args.work / "profiles" / graph / version / "cuda.sqlite")
        expected = Counter(baseline=counts[graph]) if version == "base" else Counter(
            {"32": wide[graph], "4": counts[graph] - wide[graph]})
        if stats["calls"] != expected:
            raise ValueError((graph, version, stats["calls"], expected))
        print(json.dumps(dict(graph=graph, version=version, **stats)))


if __name__ == "__main__":
    main()

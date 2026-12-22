"""Measure initialization and host waits observed immediately before CSR difference writes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3


def inspect(path):
    totals = Counter()
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        runtime = list(db.execute("""
            SELECT r.correlationId, s.value, r.end-r.start, r.globalTid
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId ORDER BY r.start
        """))
        positions = {event[0]: i for i, event in enumerate(runtime)}
        previous = {}
        for name, duration, stream, cid in db.execute("""
            SELECT s.value, k.end-k.start, k.streamId, k.correlationId FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName ORDER BY k.start
        """):
            prior = previous.get(stream)
            previous[stream] = name, duration, cid
            if 'SpVectorEWiseMultInverted' not in name or 'launch<(bool)1,' not in name:
                continue
            totals["writes"] += 1
            if not prior or "__uninitialized_fill::functor" not in prior[0]:
                continue
            totals["initializations"] += 1
            totals["initialization_ns"] += prior[1]
            start, end = positions[prior[2]], positions[cid]
            if start >= end or runtime[start][3] != runtime[end][3]:
                raise ValueError((path, prior, cid))
            for _, api, ns, tid in runtime[start+1:end]:
                if tid == runtime[start][3] and api.startswith("cudaStreamSynchronize"):
                    totals["stream_waits"] += 1
                    totals["stream_wait_ns"] += ns
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    for row in map(json.loads, (args.work / "profiles.jsonl").read_text().splitlines()):
        graph = row["graph"]
        if row["version"] == "new":
            stats = inspect(args.work / "profiles" / graph / "new" / "cuda.sqlite")
            print(json.dumps(dict(graph=graph, **stats)))


if __name__ == "__main__":
    main()

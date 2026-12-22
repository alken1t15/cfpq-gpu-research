"""Identify pairs of Thrust fills immediately before disjoint CSR unions in saved traces."""
import argparse
from collections import defaultdict, deque
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent

# Order by launch on the CPU. Only an immediately following stream wait counts.
SQL = """
WITH calls AS (
    SELECT r.globalTid, r.start, r.correlationId,
           lead(s.value) OVER w, lead(r.start) OVER w, lead(r.end) OVER w
    FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
    WINDOW w AS (PARTITION BY r.globalTid ORDER BY r.start)
)
SELECT c.*, k.streamId, k.start, k.end, s.value FROM calls c
JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=c.correlationId
JOIN StringIds s ON s.id=k.demangledName ORDER BY c.start
"""


def analyze(path, previous=None):
    checksum = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            checksum.update(chunk)
    digest = checksum.hexdigest()
    if previous is not None and digest != previous["sqlite_sha256"]:
        raise ValueError(f"{path}: trace changed")
    history = defaultdict(lambda: deque(maxlen=2))
    merge = adjacent = all_fills = 0
    totals = [dict(waits=0, wait_ns=0, fill_overlap_ns=0) for _ in range(2)]
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for thread, _, _, api, a, b, stream, start, end, kernel in db.execute(SQL):
            queue = history[thread]
            if "SpDisjointMergeFunctor" in kernel:
                merge += 1
                if len(queue) == 2 and all(fill and sid == stream for fill, sid, *_ in queue):
                    adjacent += 1
                    for stats, (_, _, wait, overlap) in zip(totals, queue):
                        if wait is not None:
                            stats["waits"] += 1
                            stats["wait_ns"] += wait
                            stats["fill_overlap_ns"] += overlap
            waits = api and api.startswith("cudaStreamSynchronize_")
            fill = "__uninitialized_fill::functor" in kernel
            all_fills += int(fill)
            queue.append((fill, stream, b - a if waits else None,
                          max(0, min(b, end) - max(a, start)) if waits else 0))
    result = dict(sqlite_sha256=digest, merges=merge, adjacent_fill_pairs=adjacent, fills=totals)
    if previous is None:
        result["all_fill_kernels"] = all_fills
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Local profile and extended folders for product-rows")
    parser.add_argument("--paired", action="store_true", help="Read check-bitmap.py profiles in root")
    args = parser.parse_args()
    root = args.root
    if args.paired:
        for record in map(json.loads, (root / "profiles.jsonl").read_text().splitlines()):
            graph, version = record["graph"], record["version"]
            trace = root / "profiles" / graph / version / "cuda.sqlite"
            print(json.dumps(dict(graph=graph, version=version, **analyze(trace))))
        return
    records = (HERE / "product-rows-api.jsonl").read_text(encoding="utf-8").splitlines()
    for row in map(json.loads, records):
        graph = row["graph"]
        paths = [root / stage / graph / "candidate/cuda.sqlite" for stage in ("profile", "extended")]
        path, = [p for p in paths if p.is_file()]
        result = analyze(path, row["variants"]["candidate"])
        print(json.dumps(dict(graph=graph, **result)), flush=True)


if __name__ == "__main__":
    main()

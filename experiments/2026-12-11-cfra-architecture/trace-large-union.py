"""Cross-check large cudaMalloc requests against the disjoint-CSR union profile."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
LIMIT = 768 << 20


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    with (HERE / "width-rows.csv").open() as stream:
        counts = {}
        for record in csv.DictReader(stream):
            sizes = counts.setdefault(record["graph"], [])
            size = 4 * (int(record["left_nnz"]) + int(record["delta_nnz"]))
            if size > LIMIT:
                sizes.append(size)
    for row in map(json.loads, (args.work / "api.jsonl").read_text().splitlines()):
        graph, version = row["graph"], row["version"]
        path = args.work / "profiles" / graph / version / "cuda.sqlite"
        if row["sqlite_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError(graph)
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
            requests = list(db.execute("""
                WITH calls AS (
                    SELECT r.start, r.correlationId, s.value,
                           lead(r.correlationId) OVER (PARTITION BY r.globalTid ORDER BY r.start) AS nextId
                    FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
                )
                SELECT v.bytes, d.value FROM calls c
                JOIN CUDA_GPU_MEMORY_USAGE_EVENTS v USING(correlationId)
                LEFT JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=c.nextId
                LEFT JOIN StringIds d ON d.id=k.demangledName
                WHERE c.value GLOB 'cudaMalloc_v*' AND v.memKind=2 AND v.bytes>?
                ORDER BY c.start
            """, (LIMIT,)))
        sizes = [size for size, name in requests]
        matched = sum("SpDisjointMergeFunctor<" in (name or "") for size, name in requests)
        print(json.dumps(dict(graph=graph, version=version, allocations=len(sizes),
                              following_disjoint=matched, same_sizes_in_order=(sizes == counts[graph] if graph in counts else None),
                              bytes=sum(sizes), largest_bytes=max(sizes, default=0))))


if __name__ == "__main__":
    main()

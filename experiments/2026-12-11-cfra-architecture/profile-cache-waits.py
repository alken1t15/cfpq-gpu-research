"""Count waits by preceding runtime call on each host thread. No causality assumed."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


def analyze(path, ref):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        events = db.execute("""
            SELECT r.globalTid, r.start, r.end, s.value, t.value LIKE '%__uninitialized_fill::functor%',
                   e.label, c.bytes
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            LEFT JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=r.correlationId
            LEFT JOIN StringIds t ON t.id=k.demangledName
            LEFT JOIN CUPTI_ACTIVITY_KIND_MEMCPY c ON c.correlationId=r.correlationId
            LEFT JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=c.copyKind
            ORDER BY r.start
        """)
        previous = {}
        totals = {}
        for thread, start, end, api, fill, direction, size in events:
            if api.startswith("cudaStreamSynchronize_"):
                kind = previous.get(thread, "unknown")
                entry = totals.setdefault(kind, dict(calls=0, ns=0))
                entry["calls"] += 1
                entry["ns"] += end - start
            if fill:
                label = "Thrust uninitialized_fill"
            elif direction == "Device-to-Host" and size == 4:
                label = "D2H 4"
            else:
                label = direction or api.split("_")[0]
            previous[thread] = label
    expected, = [v for k, v in ref["memory_and_sync_api"].items() if k.startswith("cudaStreamSynchronize_")]
    if any(sum(v[k] for v in totals.values()) != n for k, n in expected.items()):
        raise ValueError(f"{path}: stream synchronization mismatch")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(sqlite_sha256=digest, previous=totals)


def main():
    root = Path(sys.argv[1])
    for stage in ("profile", "extended"):
        for line in (root / stage / "results.jsonl").read_text().splitlines():
            row = json.loads(line)
            g = row["graph"]
            result = analyze(root / stage / g / "candidate/cuda.sqlite", row["variants"]["candidate"])
            print(json.dumps(dict(graph=g, **result)))


if __name__ == "__main__":
    main()

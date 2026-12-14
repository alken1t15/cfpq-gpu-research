"""Measure the union of segmented sort kernel intervals in the saved compact-indexed traces."""
from pathlib import Path
import json
import sqlite3
import sys


def measure(path):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        (start, end), = db.execute("""
            SELECT n.start, n.end FROM NVTX_EVENTS n LEFT JOIN StringIds s ON s.id=n.textId
            WHERE coalesce(n.text,s.value)='CFRA solve' AND n.end IS NOT NULL
        """).fetchall()
        total, count, last = 0, 0, start
        for a, b in db.execute("""
            SELECT k.start, k.end FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
            WHERE s.value LIKE '%DeviceSegmentedRadixSortKernel%' AND k.start<? AND k.end>?
            ORDER BY k.start
        """, (end, start)):
            count += 1
            total += max(0, min(b, end) - max(a, last))
            last = max(b, last)
    return dict(launches=count, sort_busy_ns=total, solve_ns=end-start)


def main(folder):
    for stage in ("profile", "extended", "largeprofile"):
        source = Path(__file__).with_name(f"compact-indexed-{stage}.jsonl")
        for r in map(json.loads, source.read_text().splitlines()):
            graph = r["graph"]
            large = stage == "largeprofile"
            path = folder / stage / graph
            stats = measure((path if large else path / "candidate") / "cuda.sqlite")
            profile = r["profile"] if large else r["variants"]["candidate"]
            if stats["solve_ns"] != profile["solve_nvtx_ns"]:
                raise ValueError(graph)
            print(json.dumps(dict(graph=graph, stage=stage, **stats)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

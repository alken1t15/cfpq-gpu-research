"""Attribute exact empty SpGEMM calls to NVTX grammar-rule categories."""

import argparse
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
import sqlite3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sqlite", type=Path)
    args = parser.parse_args()
    uri = args.sqlite.resolve(strict=True).as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        ranges = db.execute("""
            SELECT start, end, globalTid, text
            FROM NVTX_EVENTS
            WHERE text LIKE 'MxM %' AND end > start
            ORDER BY start
        """).fetchall()
        if not ranges:
            raise ValueError("No MxM ranges in trace")
        begins = [r[0] for r in ranges]
        nonempty = set()
        estimates = set()
        for start, tid, name, full_name in db.execute("""
            SELECT r.start, r.globalTid, s.value, d.value
            FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId = k.correlationId
            JOIN StringIds s ON s.id = k.shortName
            JOIN StringIds d ON d.id = k.demangledName
            WHERE s.value LIKE 'count_nz_%' OR s.value = 'kernel_call_impl'
        """):
            i = bisect_right(begins, start) - 1
            if i < 0 or ranges[i][1] <= start or ranges[i][2] != tid:
                continue
            if name.startswith("count_nz_"):
                nonempty.add(i)
            elif "count_nz_functor_t" in full_name and i not in estimates:
                estimates.add(i)
    report = defaultdict(lambda: {"calls": 0, "evaluated": 0, "empty": 0, "host_ns": 0})
    for i, (start, end, _, category) in enumerate(ranges):
        count = report[category]
        count["calls"] += 1
        count["host_ns"] += end - start
        if i in estimates:
            count["evaluated"] += 1
            count["empty"] += i not in nonempty
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

"""Attribute CUDA runtime and D2H calls to profiled CFRA multiplication families."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
import sqlite3

def summarize(path):
    uri = path.resolve(strict=True).as_uri() + '?mode=ro'
    result = defaultdict(lambda: defaultdict(lambda: {'calls': 0, 'ns': 0}))
    with sqlite3.connect(uri, uri=True) as db:
        ranges = db.execute("""
            SELECT start, end, globalTid, text FROM NVTX_EVENTS
            WHERE text LIKE 'MxM %' AND end > start ORDER BY start
        """).fetchall()
        starts = [row[0] for row in ranges]
        if not ranges:
            raise ValueError(f'No MxM time ranges in {path}')
        for name, start, end, tid in db.execute("""
            SELECT s.value, r.start, r.end, r.globalTid
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            WHERE s.value LIKE 'cudaMalloc_%' OR s.value LIKE 'cudaFree_%'
                OR s.value LIKE 'cudaMemcpyAsync_%' OR s.value LIKE 'cudaLaunchKernel_%'
                OR s.value LIKE 'cudaStreamSynchronize_%' OR s.value LIKE 'cudaDeviceSynchronize_%'
            UNION ALL
            SELECT 'D2H ' || m.bytes || ' bytes', r.start, r.end, r.globalTid
            FROM CUPTI_ACTIVITY_KIND_MEMCPY m JOIN CUPTI_ACTIVITY_KIND_RUNTIME r
                ON m.correlationId=r.correlationId
            JOIN ENUM_CUDA_MEMCPY_OPER kind ON kind.id=m.copyKind
            WHERE kind.label='Device-to-Host' AND m.bytes IN (4,36)
        """):
            i = bisect_right(starts, start) - 1
            if i < 0 or ranges[i][1] < end or ranges[i][2] != tid:
                continue
            row = result[ranges[i][3]][name]
            row['calls'] += 1
            row['ns'] += end-start
    return result

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.trace), indent=2, sort_keys=True))

if __name__ == '__main__':
    main()

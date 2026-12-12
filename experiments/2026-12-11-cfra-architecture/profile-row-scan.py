"""Pair each DeviceScan with its temporary allocation, free and next readback."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3


def analyze(path):
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        events = db.execute("""
        SELECT r.start,r.end,s.value,m.address,m.bytes,k.streamId,t.value,c.bytes
        FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
        LEFT JOIN CUDA_GPU_MEMORY_USAGE_EVENTS m ON m.correlationId=r.correlationId
        LEFT JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=r.correlationId
        LEFT JOIN StringIds t ON t.id=k.shortName
        LEFT JOIN CUPTI_ACTIVITY_KIND_MEMCPY c ON c.correlationId=r.correlationId
        WHERE k.shortName IS NOT NULL OR m.address IS NOT NULL OR c.bytes IS NOT NULL
            OR s.value GLOB 'cuda*Synchronize_*'
        ORDER BY r.start
        """)
        sequence = list(events)
    sizes, streams, syncs, after = (Counter() for _ in range(4))
    total = malloc = free = lifetime = 0
    for i, (start, end, api, ptr, size, stream, kernel, copy) in enumerate(sequence):
        if kernel != "DeviceScanInitKernel":
            continue
        total += 1
        streams[stream] += 1
        if sequence[i+1][6] != "DeviceScanKernel":
            raise ValueError("Unexpected scan sequence")
        a = sequence[i-1]
        j = i+2
        while "Synchronize" in sequence[j][2]:
            j += 1
        syncs[j-i-2] += 1
        b = sequence[j]
        if a[2].startswith('cudaMalloc') and b[2].startswith('cudaFree') and a[3] == b[3]:
            sizes[a[4]] += 1
            malloc += a[1]-a[0]
            free += b[1]-b[0]
            lifetime += b[0]-a[1]
            j += 1
        evt = sequence[j]
        after[str(evt[7]) if evt[7] else (evt[6] or evt[2])] += 1
    with path.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    return dict(scans=total, temporary=sum(sizes.values()), sizes=sizes, streams=streams,
                syncs=syncs, after=after, malloc_ns=malloc, free_ns=free, lifetime_ns=lifetime, sqlite_sha256=digest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', type=Path)
    parser.add_argument('--sides', nargs='+', default=['baseline', 'candidate'])
    args = parser.parse_args()
    for line in (args.profile / 'results.jsonl').read_text().splitlines():
        g = json.loads(line)['graph']
        v = {k: analyze(args.profile / g / k / 'cuda.sqlite') for k in args.sides}
        print(json.dumps(dict(graph=g, variants=v)), flush=True)

"""Cross-check CUDA allocation sizes and group kernels from the paired Nsight traces."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

MIB = 1 << 20


def family(short, full):
    if 'SpDisjointMergeFunctor<' in full:
        return 'disjoint_merge'
    if 'SpVectorEWiseMultInverted<' in full:
        return 'difference'
    if short.startswith(('count_nz_', 'fill_nz_')):
        return 'nsparse_count_fill'
    if short in ('count_bitmap_rows', 'fill_bitmap_rows'):
        return 'bitmap_count_fill'
    if short in ('merge_path_fill', 'merge_path_count'):
        return 'merge_path'
    if short.startswith('DeviceScan'):
        return 'scan'
    return 'other'


def analyze(path, api):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 ** 2), b''):
            digest.update(chunk)
    if api['sqlite_sha256'] != digest.hexdigest():
        raise ValueError(f'Trace has changed: {path}')
    kernels, durations = Counter(), Counter()
    allocs, volume, malloc_ns, free_ns = Counter(), Counter(), Counter(), Counter()
    frees, released = Counter(), Counter()
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        for short, full, n, ns in db.execute("""
            SELECT s.value, d.value, count(*), sum(k.end-k.start)
            FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.shortName JOIN StringIds d ON d.id=k.demangledName
            GROUP BY s.value, d.value
        """):
            group = family(short, full)
            kernels[group] += n
            durations[group] += ns
        for name, size, n, ns in db.execute("""
            SELECT s.value, m.bytes, count(*), sum(r.end-r.start)
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            JOIN CUDA_GPU_MEMORY_USAGE_EVENTS m USING(correlationId)
            WHERE m.memKind=2 AND (s.value GLOB 'cudaFree_v*' OR s.value GLOB 'cudaMalloc_v*')
            GROUP BY s.value, m.bytes
        """):
            group = next((str(x) for x in (16, 128, 768) if size <= x*MIB), 'over768')
            if name.startswith('cudaMalloc'):
                allocs[group] += n
                volume[group] += n * size
                malloc_ns[group] += ns
            else:
                frees[group] += n
                released[group] += n * size
                free_ns[group] += ns
    if (allocs != frees or volume != released or sum(kernels.values()) != api['kernels']
            or sum(durations.values()) != api['kernel_ns']
            or sum(allocs.values()) != api['calls']['cudaMalloc']
            or sum(frees.values()) != api['calls']['cudaFree']
            or sum(malloc_ns.values()) != api['durations_ns']['cudaMalloc']
            or sum(free_ns.values()) != api['durations_ns']['cudaFree']):
        raise ValueError(f'Incomplete trace accounting: {path}')
    return dict(graph=api['graph'], version=api['version'], sqlite_sha256=digest.hexdigest(),
                kernels=kernels, kernel_ns=durations, allocations=allocs, bytes=volume,
                malloc_ns=malloc_ns, free_ns=free_ns)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    for row in map(json.loads, (args.work / 'api.jsonl').read_text().splitlines()):
        path = args.work / 'profiles' / row['graph'] / row['version'] / 'cuda.sqlite'
        print(json.dumps(analyze(path, row)))


if __name__ == '__main__':
    main()

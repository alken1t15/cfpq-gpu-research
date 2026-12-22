"""Measure overlap of block-row count kernels and the cost of stream operations."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3


def analyze(path):
    counts, ns = Counter(), Counter()
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for api, calls, duration in db.execute("""
            SELECT s.value, count(*), sum(r.end-r.start) FROM CUPTI_ACTIVITY_KIND_RUNTIME r
            JOIN StringIds s ON s.id=r.nameId GROUP BY s.value
        """):
            key = api.split("_v")[0]
            if key.startswith(("cudaStreamCreate", "cudaStreamDestroy", "cudaDeviceSynchronize",
                               "cudaEventRecord", "cudaStreamSynchronize", "cudaMalloc", "cudaFree")):
                counts[key] += calls
                ns[key] += duration
        end = total = union = calls = 0
        streams = set()
        for start, stop, stream in db.execute("""
            SELECT k.start, k.end, k.streamId FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName
            WHERE instr(s.value, 'count_nz_block_row<') > 0 ORDER BY k.start
        """):
            total += stop - start
            union += max(0, stop - max(start, end))
            end = max(end, stop)
            streams.add(stream)
            calls += 1
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return dict(sqlite_sha256=sha.hexdigest(), api_calls=counts, api_ns=ns,
                count_calls=calls, distinct_streams=len(streams), count_ns=total,
                covered_ns=union, overlap_ns=total-union)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--version", choices=("base", "new"))
    args = parser.parse_args()
    for line in (args.work / "profiles.jsonl").read_text().splitlines():
        row = json.loads(line)
        g, v = row["graph"], row["version"]
        if args.version and args.version != v:
            continue
        stats = analyze(args.work / "profiles" / g / v / "cuda.sqlite")
        print(json.dumps(dict(graph=g, version=v, **stats)))


if __name__ == "__main__":
    main()

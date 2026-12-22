"""Measure changes in the CUDA API timeline for the two block cache budgets."""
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
            SELECT s.value, count(*), sum(r.end-r.start)
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            GROUP BY s.value
        """):
            key = api.split("_v")[0]
            counts[key] += calls
            ns[key] += duration
        kernels, kernel_ns = db.execute("""
            SELECT count(*), sum(end-start) FROM CUPTI_ACTIVITY_KIND_KERNEL
        """).fetchone()
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return dict(sqlite_sha256=sha.hexdigest(), calls=counts, durations_ns=ns,
                kernels=kernels, kernel_ns=kernel_ns)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    for line in (args.work / "profiles.jsonl").read_text().splitlines():
        row = json.loads(line)
        g, v = row["graph"], row["version"]
        stats = analyze(args.work / "profiles" / g / v / "cuda.sqlite")
        for api in ("cudaMalloc", "cudaFree", "cudaStreamSynchronize", "cudaDeviceSynchronize"):
            if (stats["calls"][api] != row["calls"].get(api, 0)
                    or stats["durations_ns"][api] != row["durations_ns"].get(api, 0)):
                raise ValueError((g, v, api))
        print(json.dumps(dict(graph=g, version=v, **stats)))


if __name__ == "__main__":
    main()

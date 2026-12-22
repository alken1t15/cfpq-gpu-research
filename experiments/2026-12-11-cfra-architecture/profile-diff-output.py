"""Pair CUDA traces and account for changes in the difference output allocation."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

HERE = Path(__file__).resolve().parent
inspect = runpy.run_path(str(HERE / "profile-diff-init.py"))["inspect"]


def measure(path):
    events = Counter()
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for name, calls, duration in db.execute("""
            SELECT s.value, count(*), sum(k.end - k.start) FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName GROUP BY s.value
        """):
            events["all_kernels"] += calls
            if "__uninitialized_fill::functor" in name:
                events["all_initializations"] += calls
            if "SpVectorEWiseMultInverted" in name:
                phase = "fill" if "launch<(bool)1," in name else "count"
                events[phase] += calls
                events[phase + "_ns"] += duration
    return dict(sqlite_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                **events, **inspect(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    traces = {}
    for row in map(json.loads, (args.work / "profiles.jsonl").read_text().splitlines()):
        graph, version = row["graph"], row["version"]
        group = traces.setdefault(graph, {})
        if version in group:
            raise ValueError((graph, version))
        metrics = measure(args.work / "profiles" / graph / version / "cuda.sqlite")
        group[version] = (row, metrics)
        print(json.dumps(dict(graph=graph, version=version, **metrics)))
    for graph, group in traces.items():
        (base, a), (new, b) = group["base"], group["new"]
        writes = a.get("writes", 0)
        if any(x.get("writes", 0) != writes or x.get("fill", 0) != writes for x in (a, b)):
            raise ValueError((graph, "inconsistent number of writes"))
        if a.get("count", 0) != b.get("count", 0) or base["expected"] != new["expected"]:
            raise ValueError((graph, "inconsistent inputs"))
        for key in ("initializations", "stream_waits", "all_initializations", "all_kernels"):
            if a.get(key, 0) - b.get(key, 0) != writes:
                raise ValueError((graph, key, a, b))
        delta = Counter(base["calls"])
        delta.subtract(new["calls"])
        if delta != Counter(cudaStreamSynchronize=writes):
            raise ValueError((graph, "runtime calls", delta, writes))


if __name__ == "__main__":
    main()

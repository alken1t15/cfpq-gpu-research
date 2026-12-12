"""Count same-size reuse opportunities in a trace. No allocation policy is enabled."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import sqlite3

HERE = Path(__file__).resolve().parent
activity = runpy.run_path(str(HERE / "profile-merge-storage.py"))["activity"]
LIMIT = 1 << 20


def simulate(events, target, slots):
    """Retain at most slots blocks of a single size, under a fixed byte budget."""
    cached = used = hits = peak = 0
    capacity = min(slots, LIMIT // target)
    for _, _, size, _, op in events:
        if op == 0:
            used += size
            if size == target and cached:
                cached -= 1
                hits += 1
        else:
            used -= size
            if size == target and cached < capacity:
                cached += 1
        peak = max(peak, used + cached * target)
    if used:
        raise ValueError("Nonzero final allocation balance")
    return dict(capacity=capacity, hits=hits, peak=peak)


def analyze(folder, expected, metrics):
    database = folder / "cuda.sqlite"
    with database.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != expected:
        raise ValueError("Wrong SQLite file")
    stdout = (folder / "stdout").read_text()
    n = int(re.search(r"^Graph: (\d+) vertices", stdout, re.M)[1])
    target = 4 * (n + 1)
    if int(re.search(r"^#SEdges: (\d+)", stdout, re.M)[1]) != metrics["pairs"]:
        raise ValueError("Unexpected pair count")
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        busy = activity(db)
        events = list(db.execute("""
            SELECT r.start,r.end,m.bytes,m.address,m.memoryOperationType
            FROM CUDA_GPU_MEMORY_USAGE_EVENTS m JOIN CUPTI_ACTIVITY_KIND_RUNTIME r USING(correlationId)
            JOIN StringIds s ON s.id=r.nameId
            WHERE s.value GLOB 'cudaMalloc_*' OR s.value GLOB 'cudaFree_*'
            ORDER BY r.start
        """))
    live = {}
    last = -1
    for start, end, size, ptr, op in events:
        if last > start or end < start or size <= 0:
            raise ValueError("Ambiguous allocation order")
        last = end
        if op == 0 and ptr not in live:
            live[ptr] = size
        elif op != 0 and live.pop(ptr) == size:
            continue
        else:
            raise ValueError("Unmatched allocation")
    if live:
        raise ValueError("Unmatched free")
    result = dict(sqlite_sha256=digest, vertices=n, target=target)
    for api, op in [("cudaMalloc", 0), ("cudaFree", 1)]:
        calls = [(a, b, size) for a, b, size, _, kind in events if kind == op]
        meta, = (m for name, m in metrics["memory_and_sync_api"].items() if name.startswith(api + "_"))
        if len(calls) != meta["calls"] or sum(b-a for a, b, _ in calls) != meta["ns"]:
            raise ValueError(f"{api} totals disagree")
        selected = [(a, b) for a, b, size in calls if size == target]
        result[api] = dict(total=len(calls), calls=len(selected), ns=sum(b-a for a, b in selected),
                           gpu_overlap_ns=sum(busy(a, b) for a, b in selected))
    result["simulation"] = {slots: simulate(events, target, slots) for slots in (0, 1, 4)}
    if result["simulation"][0]["peak"] != metrics["peak_tracked_cuda_bytes"]:
        raise ValueError("Inconsistent peak")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    traces = {r["graph"]: r["variants"]["candidate"]["sqlite_sha256"]
              for r in map(json.loads, (HERE / "row-scan-storage.jsonl").read_text().splitlines())}
    for line in (HERE / "row-scan-profile.jsonl").read_text().splitlines():
        row = json.loads(line)
        g = row["graph"]
        result = analyze(args.profile / g / "candidate", traces.pop(g), row["variants"]["candidate"])
        print(json.dumps(dict(graph=g, **result)), flush=True)
    if traces:
        raise ValueError("Missing profile")


if __name__ == "__main__":
    main()

"""Summarize non-overlapping host time and CUDA allocation events from a diagnostic run."""
import argparse
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def analyze(row, db):
    graph = row["graph"]
    ranges = db.execute("""
        SELECT coalesce(n.text, s.value), n.start, n.end FROM NVTX_EVENTS n
        LEFT JOIN StringIds s ON s.id=n.textId WHERE n.end IS NOT NULL ORDER BY n.start
    """).fetchall()
    (_, start, end), = [r for r in ranges if r[0] == "CFRA solve"]
    rounds = [dict(i=i+1, start_ns=a-start, duration_ns=b-a, peak_bytes=0, api_ns=Counter(), op_ns=Counter())
              for i, (name, a, b) in enumerate(r for r in ranges if r[0] == "round")]
    starts = [start+r["start_ns"] for r in rounds]
    if len(rounds) != row["diagnostic"]["iterations"]:
        raise ValueError(graph)

    def locate(t):
        j = bisect_right(starts, t) - 1
        if j >= 0 and t < starts[j] + rounds[j]["duration_ns"]:
            return rounds[j]

    last = start
    counts, totals, labels = Counter(), Counter(), Counter()
    for name, a, b in ranges:
        if not (name or "").startswith("op|"):
            continue
        r = locate(a)
        if a < last or b > end or r is None or r != locate(b-1):
            raise ValueError((graph, name, a, b, last))
        last = b
        op = name.split("|")[1]
        r["op_ns"][op] += b-a
        labels[name[3:]] += b-a
        totals[op] += b-a
        counts[op] += 1
    # Allocation lifetimes describe logical device memory, not physical residency.
    current, peak = 0, 0
    live, largest_at_peak = Counter(), []
    peak_time = 0
    j = 0
    for t, name, size in db.execute("""
        SELECT m.start, lower(coalesce(e.label,e.name)), m.bytes FROM CUDA_GPU_MEMORY_USAGE_EVENTS m
        JOIN ENUM_CUDA_DEV_MEM_EVENT_OPER e ON e.id=m.memoryOperationType
        JOIN ENUM_CUDA_MEM_KIND k ON k.id=m.memKind
        WHERE k.name='CUDA_MEMOPR_MEMORY_KIND_DEVICE' ORDER BY m.start, m.rowid
    """):
        while j < len(starts) and starts[j] <= t:
            rounds[j]["peak_bytes"] = current
            j += 1
        if any(s in name for s in ("free", "dealloc", "release")):
            current -= size
            live[size] -= 1
        elif "alloc" in name:
            current += size
            live[size] += 1
        if current > peak:
            peak = current
            peak_time = t
            largest_at_peak = sorted(live.elements(), reverse=True)[:5]
        r = locate(t)
        if r:
            r["peak_bytes"] = max(current, r["peak_bytes"])
    if current or peak != row["profile"]["peak_tracked_cuda_bytes"]:
        raise ValueError((graph, peak, current))
    api, frequency = Counter(), Counter()
    for name, a, b in db.execute("""
        SELECT s.value, r.start, r.end FROM CUPTI_ACTIVITY_KIND_RUNTIME r
        JOIN StringIds s ON s.id=r.nameId WHERE r.start>=? AND r.end<=?
    """, (start, end)):
        kind = name.split("_v")[0]
        api[kind] += b-a
        frequency[kind] += 1
        r = locate(a)
        if r:
            r["api_ns"][kind] += b-a
    # Attribute kernels by the start of their launch API. Their device executions can overlap.
    scopes = [(a, b, name[3:]) for name, a, b in ranges if (name or "").startswith("op|")]
    times = [a for a, _, _ in scopes]

    def operation(t):
        i = bisect_right(times, t) - 1
        return scopes[i][2] if i >= 0 and t < scopes[i][1] else "other"

    kernel_ns = Counter()
    by_kernel = Counter()
    sort_ns = Counter()
    sort_intervals = []
    for launch, name, ns, device_start in db.execute("""
        SELECT r.start, s.value, k.end-k.start, k.start FROM CUPTI_ACTIVITY_KIND_KERNEL k
        JOIN StringIds s ON s.id=k.demangledName
        JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId=k.correlationId
        WHERE r.start>=? AND r.start<?
    """, (start, end)):
        label = operation(launch)
        kernel_ns[label] += ns
        by_kernel[name] += ns
        if "DeviceSegmentedRadixSortKernel" in name:
            sort_ns[label] += ns
            sort_intervals.append((device_start, device_start+ns))
    busy, last_end = 0, start
    for a, b in sorted(sort_intervals):
        busy += max(0, min(b, end)-max(last_end, a))
        last_end = max(last_end, b)
    largest, cumulative, merges = Counter(), Counter(), Counter()
    for i, symbol, retained, delta in row["profile"]["large_merges"]:
        largest[symbol] = max(largest[symbol], retained+delta)
        cumulative[symbol] += retained+delta
        merges[symbol] += 1
    return dict(graph=graph, solve_ns=end-start, peak_bytes=peak, counts=counts, op_ns=totals,
                peak_op=operation(peak_time), largest_at_peak=largest_at_peak,
                sort_ns=sort_ns, sort_launches=len(sort_intervals), sort_busy_ns=busy,
                other_ns=end-start-sum(totals.values()), by_label_ns=labels, api_ns=api, api_calls=frequency,
                kernel_ns_by_launch=kernel_ns, top_kernels_ns=dict(by_kernel.most_common(10)),
                largest_merge_pairs=largest, cumulative_merge_pairs=cumulative, large_merges=merges, rounds=rounds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder.resolve()
    ref = {r["graph"]: r for r in read(HERE / "compact-indexed-large.jsonl")}
    for row in read(folder / "results.jsonl"):
        graph = row["graph"]
        for key in ("cfra_graph", "grammar_sha256", "plan", "expected"):
            if row[key] != ref[graph][key]:
                raise ValueError((graph, key))
        for key in ("pairs", "storedpairs", "iterations"):
            if row["diagnostic"][key] != ref[graph]["diagnostic"][key]:
                raise ValueError((graph, key))
        path = folder / graph / "cuda.sqlite"
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
            result = analyze(row, db)
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(2**20), b""):
                digest.update(block)
        result["sqlite_sha256"] = digest.hexdigest()
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()

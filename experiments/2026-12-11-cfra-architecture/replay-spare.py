"""Simulate one spare allocation above the regular cache's total capacity."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
MIB = 1 << 20
BASE = 128 * MIB


def simulate(events, step, cap, medium):
    live, spare = {}, []
    active = cached = extra = peak = hits = volume = 0
    for op, token, amount in events:
        if amount <= BASE:
            unit = 65536 if amount <= 16 * MIB else medium
        else:
            unit = step if amount <= cap else 1
        size = (amount + unit - 1) // unit * unit
        if op == "ALLOC":
            if size <= 0 or token in live:
                raise ValueError(token)
            live[token] = size
            active += size
            if size > BASE:
                if size == extra:
                    hits += 1
                    volume += size
                extra = 0
            elif size in spare:
                spare.remove(size)
                cached -= size
                hits += 1
                volume += size
        elif op == "FREE" and live.pop(token) == size:
            active -= size
            if size <= BASE:
                while len(spare) >= 16 or cached + size > BASE:
                    cached -= spare.pop(0)
                spare.append(size)
                cached += size
            elif size <= cap:
                extra = size
        else:
            raise ValueError((op, token, amount))
        peak = max(peak, active + cached + extra)
    if live or active or sum(spare) != cached:
        raise ValueError("Incomplete allocator trace")
    return len(events) // 2 - hits, volume, peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--medium-kib", type=int, default=1024)
    args = parser.parse_args()
    medium = args.medium_kib * 1024
    reference = runpy.run_path(str(HERE / "replay-cache-cap.py"))["simulate"]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["graph", "cap_mib", "step_mib", "misses", "reused_bytes", "peak_bytes"])
    configs = [(0, 0), (256, 16), (512, 16), (768, 4), (768, 8), (768, 16), (768, 32), (1536, 16)]
    for row in map(json.loads, (HERE / "block-budget-replay.jsonl").read_text().splitlines()):
        graph = row["graph"]
        path = args.work / "probe" / (graph + ".err")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["trace_sha256"]:
            raise ValueError(graph)
        events = [(op, key, int(n)) for op, key, n in map(str.split, path.read_text().splitlines())]
        for cap, step in configs:
            data = simulate(events, step * MIB, cap * MIB, medium)
            if not cap and data != reference(events, BASE, medium):
                raise ValueError("Baseline mismatch")
            writer.writerow([graph, cap, step, *data])


if __name__ == "__main__":
    main()

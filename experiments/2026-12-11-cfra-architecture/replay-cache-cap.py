"""Estimate misses, reuse volume and peak bytes with 64 KiB cache classes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MIB = 1 << 20


def simulate(events, limit, large_step):
    live, spare = {}, []
    active = cached = peak = hits = volume = 0
    for op, ptr, amount in events:
        size = amount
        if size <= limit:
            step = 65536 if amount <= 16 * MIB else large_step
            size = (size + step-1) // step * step
        if op == "ALLOC":
            if size <= 0 or ptr in live:
                raise ValueError(ptr)
            live[ptr] = size
            active += size
            if size in spare:
                spare.remove(size)
                cached -= size
                hits += 1
                volume += size
        elif op == "FREE" and live.pop(ptr) == size:
            active -= size
            if size <= limit:
                while len(spare) >= 16 or cached + size > limit:
                    cached -= spare.pop(0)
                spare.append(size)
                cached += size
        else:
            raise ValueError((op, ptr, amount))
        peak = max(peak, active + cached)
    if live or active or sum(spare) != cached:
        raise ValueError("Incomplete allocator trace")
    return len(events)//2-hits, volume, peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--steps", action="store_true")
    parser.add_argument("--limit", type=int, default=128)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["graph", "limit_mib", "large_step_kib", "misses", "reused_bytes", "peak_bytes"])
    configs = ([(args.limit, step) for step in (64, 256, 512, 1024, 2048, 4096)]
               if args.steps else [(limit, 64) for limit in (16, 32, 64, 96, 128, 256)])
    for row in map(json.loads, (HERE / "block-budget-replay.jsonl").read_text().splitlines()):
        graph = row["graph"]
        path = args.work / "probe" / (graph + ".err")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["trace_sha256"]:
            raise ValueError(graph)
        events = [(op, key, int(n)) for op, key, n in map(str.split, path.read_text().splitlines())]
        for cap, step in configs:
            if (cap * 1024) % step:
                raise ValueError("Class step must divide capacity")
            writer.writerow([graph, cap, step, *simulate(events, cap*MIB, step*1024)])


if __name__ == "__main__":
    main()

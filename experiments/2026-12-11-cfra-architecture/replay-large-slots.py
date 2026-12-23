"""Model a bounded FIFO for returned large blocks and explicit device headroom."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MIB = 1 << 20
BASE = 128 * MIB
RESERVE = 1024 * MIB


def simulate(events, slots, upper, room, budget):
    live, small, large = {}, [], []
    active = cached = extra = peak = hits = volume = requests = 0
    for op, token, amount in events:
        unit = 65536 if amount <= 16*MIB else MIB if amount <= BASE else 16*MIB if amount <= upper else 1
        size = (amount + unit - 1) // unit * unit
        if op == "ALLOC":
            if size <= 0 or token in live:
                raise ValueError(token)
            live[token] = size
            active += size
            if size in small:
                small.remove(size)
                cached -= size
            elif size in large:
                large.remove(size)
                extra -= size
                hits += 1
                volume += size
            elif size > BASE and large:
                if slots > 1:
                    requests += 1
                while large and (slots == 1 or active + cached + extra + RESERVE > room):
                    extra -= large.pop(0)
        elif op == "FREE" and live.pop(token) == size:
            active -= size
            if size <= BASE:
                while len(small) >= 16 or cached + size > BASE:
                    cached -= small.pop(0)
                small.append(size)
                cached += size
            elif size <= upper:
                while len(large) >= slots or extra + size > budget:
                    extra -= large.pop(0)
                requests += 1
                if active + cached + extra + size + RESERVE <= room:
                    large.append(size)
                    extra += size
        else:
            raise ValueError((op, token, amount))
        peak = max(peak, active + cached + extra)
    if live or active or sum(small) != cached or sum(large) != extra:
        raise ValueError("Incomplete allocator trace")
    return hits, volume, peak, requests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["graph", "room_mib", "slots", "max_block_mib", "budget_mib", "large_hits",
                     "large_reused_bytes", "peak_bytes", "memory_queries"])
    for row in map(json.loads, (HERE / "block-budget-replay.jsonl").read_text().splitlines()):
        graph = row["graph"]
        path = args.work / "probe" / (graph + ".err")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["trace_sha256"]:
            raise ValueError(graph)
        events = [(op, key, int(n)) for op, key, n in map(str.split, path.read_text().splitlines())]
        for room in (5120, 5632, 5888):
            for slots, upper, budget in ((1, 768, 768), (2, 768, 768), (2, 768, 1024),
                                         (2, 768, 1536), (3, 768, 1536), (2, 1536, 2048)):
                data = simulate(events, slots, upper*MIB, room*MIB, budget*MIB)
                writer.writerow([graph, room, slots, upper, budget, *data])


if __name__ == "__main__":
    main()

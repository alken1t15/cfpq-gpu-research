"""Replay DeviceAllocator lifetimes for a FIFO of 16 exact-size blocks."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def replay(events, limit):
    live, spare = {}, []
    active = cached = peak = max_cache = hits = allocated = 0
    for op, key, size in events:
        if op == "ALLOC":
            if size <= 0 or key in live:
                raise ValueError((op, key, size))
            if size in spare:
                hits += 1
                cached -= size
                spare.remove(size)
            active += size
            live[key] = size
            allocated += 1
        elif op == "FREE":
            if live.pop(key) != size:
                raise ValueError((op, key, size))
            active -= size
            if size <= limit:
                while len(spare) >= 16 or cached + size > limit:
                    cached -= spare.pop(0)
                spare.append(size)
                cached += size
        else:
            raise ValueError(op)
        peak = max(peak, active + cached)
        max_cache = max(max_cache, cached)
    if live or active or not allocated or sum(spare) != cached:
        raise ValueError("Invalid trace")
    return dict(allocations=allocated, hits=hits, misses=allocated-hits,
                peak_bytes=peak, peak_cached_bytes=max_cache)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    w = args.work
    refs = {x["graph"]: x for x in map(json.loads, (HERE / "cpu-solver-five.jsonl").read_text().splitlines())}
    for path in sorted((w / "probe").glob("*.err")):
        name = path.stem
        ref = refs[name]
        with (w / "inputs" / name / "cfg" / name / "case.csv").open() as source:
            (graph, grammar, count), = csv.reader(source)
        if (digest(Path(graph)) != ref["cfg_bench_graph"] or digest(Path(grammar)) != ref["grammar_sha256"]
                or int(count) != ref["expected"] or f"#SEdges: {count}" not in path.with_suffix(".out").read_text().splitlines()):
            raise ValueError(name)
        events = [(op, key, int(size)) for op, key, size in map(str.split, path.read_text().splitlines())]
        model = {mb: replay(events, mb << 20) for mb in (1, 2, 4, 8, 16, 32, 64)}
        print(json.dumps(dict(graph=name, pairs=int(count), trace_sha256=digest(path),
                              shim_sha256=digest(w / "probe/trace.so"), limits_mib=model)))


if __name__ == "__main__":
    main()

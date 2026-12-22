"""Check FIFO hit predictions against paired CUDA calls and measured allocation peaks."""
import argparse
import csv
import json
from pathlib import Path
import sys


def load(path):
    return list(map(json.loads, path.read_text().splitlines()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("profiles", type=Path)
    args = parser.parse_args()
    traces = {(r["graph"], r["version"]): r for r in load(args.profiles)}
    predictions = load(args.replay)
    if len(traces) != len(predictions) * 2:
        raise ValueError("Missing or repeated traces")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["graph", "predicted_saved", "malloc_base", "malloc_new", "free_base", "free_new",
                     "sync_base", "sync_new", "peak_base_bytes", "peak_new_bytes", "board_base_mib", "board_new_mib"])
    for row in predictions:
        graph, model = row["graph"], row["limits_mib"]
        pair = [traces[graph, v] for v in ("base", "new")]
        if not all(p["expected"] == row["pairs"] for p in pair):
            raise ValueError(graph)
        predicted = model["1"]["misses"] - model["16"]["misses"]
        alloc = [p["calls"]["cudaMalloc"] for p in pair]
        free = [p["calls"]["cudaFree"] for p in pair]
        sync = [sum(n for key, n in p["calls"].items() if "Synchronize" in key) for p in pair]
        if alloc != free or alloc[0] - alloc[1] != predicted:
            raise ValueError((graph, predicted, alloc, free))
        writer.writerow([graph, predicted, *alloc, *free, *sync,
                         *(p["peak_device_bytes"] for p in pair), *(p["sampled_board_peak_mib"] for p in pair)])


if __name__ == "__main__":
    main()

"""Count cache markers and allocator calls in separately instrumented CUDA processes."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

HERE = Path(__file__).resolve().parent
activity = runpy.run_path(str(HERE / "profile-merge-storage.py"))["activity"]


def analyze(path, metrics):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        busy = activity(db)
        totals = {}
        for api, start, end in db.execute("""
            SELECT s.value, r.start, r.end FROM CUPTI_ACTIVITY_KIND_RUNTIME r
            JOIN StringIds s ON s.id=r.nameId
            WHERE s.value GLOB 'cudaEventRecord*' OR s.value GLOB 'cudaMalloc_*'
                OR s.value GLOB 'cudaFree_*' OR s.value GLOB 'cuda*Synchronize_*'
        """):
            entry = totals.setdefault(api, dict(calls=0, ns=0, gpu_overlap_ns=0))
            entry["calls"] += 1
            entry["ns"] += end - start
            entry["gpu_overlap_ns"] += busy(start, end)
        for key, summary in metrics["memory_and_sync_api"].items():
            if any(totals[key][k] != v for k, v in summary.items()):
                raise ValueError(f"{path}: inconsistent CUDA API totals")
        live = {}
        peak = current = 0
        for ptr, size, kind in db.execute("""
            SELECT m.address,m.bytes,m.memoryOperationType FROM CUDA_GPU_MEMORY_USAGE_EVENTS m
            JOIN CUPTI_ACTIVITY_KIND_RUNTIME r USING(correlationId)
            JOIN StringIds s ON r.nameId=s.id
            WHERE s.value GLOB 'cudaMalloc_*' OR s.value GLOB 'cudaFree_*'
            ORDER BY r.start
        """):
            if not kind:
                if ptr in live:
                    raise ValueError("Block still in use")
                live[ptr] = size
                current += size
                peak = max(peak, current)
            else:
                if live.pop(ptr) != size:
                    raise ValueError("Size mismatch at free")
                current -= size
        if live or current or peak != metrics["peak_tracked_cuda_bytes"]:
            raise ValueError("Lifetime or peak mismatch")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(api=totals, peak=peak, sqlite_sha256=digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    folder = parser.parse_args().profile
    for line in (folder / "results.jsonl").read_text().splitlines():
        task = json.loads(line)
        g = task["graph"]
        result = {k: analyze(folder / g / k / "cuda.sqlite", metrics)
                  for k, metrics in task["variants"].items()}
        print(json.dumps(dict(graph=g, variants=result)), flush=True)


if __name__ == "__main__":
    main()

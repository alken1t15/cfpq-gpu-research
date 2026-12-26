"""Recompute the table and audit all timing and coordinate records."""
import json
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parent
totals = {}
for group in ("paired", "field"):
    manifest = json.loads((ROOT / f"{group}-manifest.json").read_text())
    hashes = manifest["sha256"]
    assert hashes["reference"]["libcubool.so"] == hashes["standard"]["libcubool.so"]
    records = [json.loads(row) for row in (ROOT / f"{group}-results.jsonl").read_text().splitlines()]
    names = list(manifest["options"])
    assert len(records) == 5 * len(names) * len(manifest["tasks"])
    for task in manifest["tasks"]:
        graph, mode = task["graph"], task["mode"]
        print(graph, mode)
        for key in names:
            verify = json.loads((ROOT / "verification.json").read_text())[f"{graph}/{mode}/{key}"]
            assert verify["status"] == "exact" and verify["pairs_sha256"] == task["pairs_sha256"]
            rows = [r for r in records if (r["graph"], r["mode"], r["variant"]) == (graph, mode, key)]
            assert [r["repeat"] for r in rows] == list(range(1, 6))
            assert all(r["status"] == "ok" and r["pairs"] == task["expected"] for r in rows)
            times = [r["solver_seconds"] * 1000 for r in rows]
            totals[key] = totals.get(key, 0) + mean(times)
            print(f"  {key:10s} {mean(times):8.3f} ± {stdev(times):6.3f} ms",
                  {str(r["counters"]) for r in rows})
print("Sums of means (ms) and change vs standard")
for key, value in totals.items():
    print(f"{key:10s} {value:8.3f} {100*(value/totals['standard'] - 1):+6.2f}%")

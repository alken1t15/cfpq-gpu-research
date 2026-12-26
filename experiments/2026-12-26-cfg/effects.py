"""Print paired effects and five round-level contrasts from saved sweep tables."""
import csv
from pathlib import Path
import statistics
import json

root = Path(__file__).parent
for case in ("atom-original", "wc-original", "wc-rewritten", "luindex-original"):
    meta = json.loads((root / (case + "-manifest.json")).read_text())
    with (root / (case + ".csv")).open() as src:
        grid = {int(r["mask"]): [1000 * float(r[f"s{i}"]) for i in range(1, 6)]
                for r in csv.DictReader(src)}
    full = 2 ** len(meta["flags"]) - 1
    means = {mask: statistics.mean(times) for mask, times in grid.items()}
    best = min(means, key=means.get)
    print(case, "none, all, best (ms), mask:", means[0], means[full], means[best], best)
    for i, flag in enumerate(meta["flags"]):
        bit = 1 << i
        masks = [mask for mask in grid if not mask & bit and mask | bit in grid]
        if meta.get("contrast", False):
            masks = [full ^ bit]
        differences = [statistics.mean(grid[m][j] - grid[m | bit][j] for m in masks) for j in range(5)]
        print(f"{flag:10} paired {statistics.mean(differences):8.4f} ms  "
              f"rounds {min(differences):8.4f} .. {max(differences):8.4f}  "
              f"without {means[full ^ bit]:8.4f} ms")

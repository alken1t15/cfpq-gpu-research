"""Render the measured bin distribution and paired speedups for the report."""
import argparse
import json
from pathlib import Path
from statistics import median

import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("census", type=Path)
    parser.add_argument("relations", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    census = json.loads(args.census.read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in args.relations.read_text(encoding="utf-8").splitlines()]
    if not rows or not all(row["equal"] for row in rows):
        raise ValueError("A correct paired result is required for every plotted run")
    names = ("jsonpath", "jiaozi", "avrora", "luindex")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, (counts, speed) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    left = [0.0] * len(names)
    classes = [census[name]["classes"] for name in names]
    for key, label, color in [("empty", "Пустое", "#324d69"),
                              ("short_rows_only", "Короткие строки", "#4a8f88"),
                              ("with_large_rows", "Есть длинные строки", "#de9d59")]:
        pct = [100 * value.get(key, 0) / sum(value.values()) for value in classes]
        counts.barh(names, pct, left=left, height=0.46, label=label, color=color)
        left = [previous + width for previous, width in zip(left, pct)]
    counts.set(title="Группы строк в базовой трассе", xlabel="Доля вызовов SpGEMM, %", xlim=(0, 100))
    counts.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False)
    counts.invert_yaxis()

    ratios = []
    pair_ratios = []
    for name in names:
        variants = [row["variants"] for row in rows if row["graph"] == name]
        before = median(data["baseline"]["analysis_seconds"] for data in variants)
        after = median(data["trial"]["analysis_seconds"] for data in variants)
        ratios.append(before / after)
        pair_ratios.append([data["baseline"]["analysis_seconds"] / data["trial"]["analysis_seconds"]
                            for data in variants])
    speed.barh(names, ratios, color="#326b83", height=0.46)
    speed.axvline(1, color="#414b58", linestyle="--", linewidth=1)
    for y, (ratio, pairs) in enumerate(zip(ratios, pair_ratios)):
        speed.scatter(pairs, [y] * len(pairs), s=25, color="white", edgecolor="#263b4b", zorder=3,
                      label="Отдельные пары" if y == 0 else None)
        speed.text(max(ratio, *pairs) + 0.025, y, f"{ratio:.2f}×".replace(".", ","), va="center")
    speed.set(title="Парные замеры без профилировщика", xlabel="Отношение медиан времени анализа",
              xlim=(0, max(1.25, max(map(max, pair_ratios)) + 0.19)))
    speed.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)
    speed.invert_yaxis()
    for axis in (counts, speed):
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(axis="y", length=0)
        axis.grid(axis="x", color="#e0e6ea", linewidth=0.7)
        axis.set_axisbelow(True)
    fig.savefig(args.output, dpi=185, bbox_inches="tight")


if __name__ == "__main__":
    main()

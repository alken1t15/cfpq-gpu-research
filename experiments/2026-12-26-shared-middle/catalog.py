"""Audit one row per pinned graph and CNF and exclude the extra small control."""
import csv
import json
from pathlib import Path
from results import audit, check, HERE


def collect():
    previous = HERE.parent / "2026-12-26-block-catalog/data/manifest.json"
    catalog = json.loads(previous.read_text())["tasks"]
    key = lambda t: (t["graph"], t["mode"])
    expected = {key(t): t for t in catalog}
    rows, reference = {}, None
    for series in ("java", "controls", "remaining"):
        folder = HERE / series
        audit(folder)
        m = json.loads((folder / "manifest.json").read_text())
        common = {k: m[k] for k in ("options", "sha256", "hardware", "repeats", "threads", "warmup", "timeout")}
        if reference is None:
            reference = common
        check(reference == common, "Different builds or protocol")
        with (folder / "summary.csv").open(newline="") as src:
            for task, row in zip(m["tasks"], csv.DictReader(src), strict=True):
                tag = key(task)
                if tag == ("bzip", "original"):
                    continue
                check(tag not in rows and tag == key(row) and task == expected[tag], tag)
                rows[tag] = dict(category=task["category"], **row)
    check(len(rows) == len(expected) == 50, "Incomplete catalog")
    ordered = [rows[key(t)] for t in catalog]
    with (HERE / "catalog.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(ordered[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)
    return ordered


def report(rows, name):
    common = [r for r in rows if r["change_pct"]]
    a, b = [sum(float(r[k + "_s"]) for r in common) for k in ("standard", "middle")]
    print(name, len(common), f"{a:.6f} -> {b:.6f}, {100*(b/a-1):+.2f}%, {a/b:.2f}x",
          "middle total", sum(float(r["middle_s"] or 0) for r in rows),
          "faster", sum(float(r["change_pct"]) < 0 for r in common))


if __name__ == "__main__":
    data = collect()
    report(data, "catalog")
    for mode in ("original", "rewritten"):
        report([r for r in data if r["mode"] == mode], mode)
    report([r for r in data if r["mode"] == "rewritten" and r["category"] == "java_points_to"], "Java")
    report([r for r in data if r["folded"] == "0"], "inactive")
    for r in data:
        if float(r["change_pct"] or 0) >= 5:
            print("RECHECK", r["graph"], r["mode"], r["change_pct"])

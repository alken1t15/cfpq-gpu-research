"""Audit further paired measurements and compare GPU fill time to solver changes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "summarize-bitmap.py"))


def load(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


def check(value, error):
    if not value:
        raise ValueError(error)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    w = args.work
    root = w / "affected"
    pins = json.loads((w / "series/manifest.json").read_text())["sha256"]
    check(pins["cfra"] == digest(root / "cfra"), "CFRA")
    for v in ("base", "new"):
        check(pins[v] == digest(root / v / "libcubool.so"), v)
    catalog = list(S["REFS"])
    raw = []
    summary = {}
    for series in ("series", "repeat"):
        folder = root / series
        cfg = json.loads((folder / "manifest.json").read_text())
        check(cfg["sha256"] == pins and cfg["repeats"] == 5 and cfg["reverse"] == (series == "repeat"), series)
        groups = S["read"](folder / "results.jsonl")
        check(list(groups) == cfg["graphs"], "coverage")
        for graph, rows in groups.items():
            summary.setdefault(graph, []).append(rows)
            for (v, i), row in rows.items():
                expected = 1 + ((catalog.index(graph) + i - 1 + cfg["reverse"] + (v=="new")) % 2)
                check(row["position"] == expected, graph)
                for name in ("stdout", "stderr"):
                    log = folder / graph / f"{i}-{v}" / name
                    check(row[name + "_sha256"] == digest(log), log)
                raw.append(dict(series=series, **row))
    out = HERE / "fill-rows-affected"
    Path(str(out)+"-pairs.jsonl").write_text("".join(json.dumps(r)+"\n" for r in raw))
    before = [S["read"](w / phase / "results.jsonl") for phase in ("series", "repeat", "short1", "short2")]
    profile = {(r["graph"], r["version"]): r for r in load(root / "api.jsonl")}
    with out.with_suffix(".csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["graph", "pairs_per_version", "base_s", "new_s", "saved_pct",
                         "extra_saved_pct", "base_fill_ms", "new_fill_ms", "fill_calls", "base_sha", "new_sha"])
        for g, tail in summary.items():
            check(len(tail) == 2, g)
            stats = S["summarize"](g, [d[g] for d in before] + tail)
            extra = S["summarize"](g, tail)
            times, hashes, calls = [], [], []
            for v in ("base", "new"):
                path = root / "profiles" / g / v / "cuda.sqlite"
                hashes.append(digest(path))
                check(hashes[-1] == profile[g, v]["sqlite_sha256"], path)
                with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                    n, ns = db.execute("""
                        SELECT count(*), coalesce(sum(end-start),0)
                        FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
                        WHERE s.value LIKE '%SpVectorEWiseMultInverted%launch<(bool)1,%'
                    """).fetchone()
                times.append(ns / 1e6)
                calls.append(n)
            check(calls[0] == calls[1] and stats["runs_per_version"] == 30, g)
            writer.writerow([g, 30, stats["base"], stats["new"], stats["saved_pct"],
                             extra["saved_pct"], *times, calls[0], *hashes])


if __name__ == "__main__":
    main()

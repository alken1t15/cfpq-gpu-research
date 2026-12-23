"""Audit a paired experiment and export raw data, comparisons and trace summaries."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import statistics

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "summarize-bitmap.py"))


def load(path):
    return list(map(json.loads, path.read_text().splitlines()))


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("prefix")
    args = parser.parse_args()
    w = args.work
    prefix = args.prefix

    def dest(name):
        return HERE / (prefix + "-" + name)

    def save(name, value):
        dest(name).write_text(json.dumps(value, ensure_ascii=False) + "\n")

    pins = dict(json.loads((w / "series/manifest.json").read_text())["sha256"])
    check(pins["cfra"] == digest(w / "cfra"), "cfra")
    tests = {}
    for v in ("base", "new"):
        check(pins[v] == digest(w / v / "libcubool.so"), v)
        tests[v] = {}
        suites = ["tests", "boundary", "disjoint"]
        if (w / "step").exists():
            suites.append("classes")
        if (w / "fill-rows").exists():
            suites.append("fill")
        for case in suites:
            result = json.loads((w / f"{v}-{case}.json").read_text())
            check(result["library_sha256"] == pins[v] and result["checks"] > 0, case)
            tests[v][case] = result["cases"]
        mxm = json.loads((w / f"{v}-mxm.json").read_text())
        check(mxm["sha256"] == pins[v] and mxm["passed"] == mxm["total"] > 0, "mxm")
        tests[v]["mxm"] = mxm["results"]
        checks = (w / f"{v}-shared.log").read_text().splitlines()
        check(checks == ["21 exact relations OK", "20 mixed exact checks OK, including alias and recovery"], "batch")
        tests[v]["batch"] = checks
        check("Difference dimension and pair checks passed" in (w / f"{v}-dimensions.log").read_text(), "dimensions")
    check(tests["base"] == tests["new"], "different matrix results")
    save("tests.json", dict(sha256=pins, both=tests["base"]))
    edges = json.loads((w / "edge/results.json").read_text())
    check(len(edges) == 60 and all(row["passed"] for row in edges), "edge")
    save("edge.json", edges)
    exact = load(w / "exact.jsonl") + load(w / "exact-rest.jsonl")
    refs = load(HERE / "block-budget-exact.jsonl")
    check(len(exact) == 40 and {r["graph"]: r for r in exact} == {r["graph"]: r for r in refs}, "coordinates")
    dest("exact.jsonl").write_text("".join(json.dumps(r)+"\n" for r in exact))
    print("exact", sum(r["expected"] for r in exact), "mxm", len(tests["base"]["mxm"]))

    catalog = list(S["REFS"])
    short = (w / "short.txt").read_text().split()
    runs = {n: [] for n in catalog}
    manifests = {}
    raw = []
    for label in ["series", "repeat"] + (["short1", "short2"] if short else []):
        path = w / label
        manifest = json.loads((path / "manifest.json").read_text())
        manifests[label] = manifest
        check(manifest["sha256"] == pins and manifest["repeats"] == 5, label)
        check(manifest["reverse"] == (label in ("repeat", "short2")), "order")
        graphs = short if label.startswith("short") else catalog
        data = S["read"](path / "results.jsonl")
        check(list(data) == graphs == manifest["graphs"], "coverage")
        for graph, rows in data.items():
            runs[graph].append(rows)
            for (v, i), row in rows.items():
                expected = 1 + ((catalog.index(graph) + i - 1 + manifest["reverse"] + (v=="new")) % 2)
                check(row["position"] == expected, (label, graph, i))
                folder = path / graph / f"{i}-{v}"
                for output in ("stdout", "stderr"):
                    check(row[output + "_sha256"] == digest(folder / output), folder)
                raw.append(dict(series=label, **row))
    save("builds.json", manifests)
    dest("pairs.jsonl").write_text("".join(json.dumps(r)+"\n" for r in raw))
    for fn in ["base.sha256", "candidate.sha256", "summary.csv", "profiles.jsonl", "api.jsonl"]:
        shutil.copyfile(w / fn, dest(fn))
    print("timed", len(raw), "rechecked", short)
    with dest("results.csv").open("w") as stream:
        writer = None
        for g, groups in runs.items():
            row = S["summarize"](g, groups[:2])
            again = row["saved_pct"] <= -3 or row["saved"] <= -0.020
            check(again == (g in short), g)
            for key, batch in [("first", groups[:1]), ("second", groups[1:2]), ("all", groups)]:
                stats = S["summarize"](g, batch)
                for col in ("base", "new", "saved_pct"):
                    row[key + "_" + col] = stats[col]
            diff = [q["new", i]["solver_seconds"]-q["base", i]["solver_seconds"]
                    for q in groups for i in range(1, 6)]
            row.update(all_pairs=len(diff), all_slower=sum(x>0 for x in diff), all_delta_sd=statistics.stdev(diff))
            if not writer:
                writer = csv.DictWriter(stream, row.keys(), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            if again:
                print(g, row["all_pairs"], round(row["all_saved_pct"], 2), row["all_slower"])
    print(dest("summary.csv").read_text().splitlines()[1:3])


if __name__ == "__main__":
    main()

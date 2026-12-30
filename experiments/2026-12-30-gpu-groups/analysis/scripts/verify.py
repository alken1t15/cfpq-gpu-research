"""Validate the public snapshot and derive paired statistics without running CUDA."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from math import isclose
from pathlib import Path
from statistics import mean, median, stdev

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results"


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def records(name):
    with (DATA / name).open(encoding="utf-8") as src:
        for line in src:
            yield json.loads(line)


def key(r):
    return r["graph"], r["mode"], str(r["variant"])


def require(ok, context):
    if not ok:
        raise ValueError(f"Inconsistent benchmark data: {context}")


def load():
    hashes = json.loads((DATA / "completed.json").read_text())
    require(len(hashes) == 6, "completed.json")
    for name, digest in hashes.items():
        require(hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest, name)
    meta = json.loads((DATA / "manifest.json").read_text())
    tasks = {(t["graph"], t["mode"]): t for t in meta["tasks"]}
    graphs = read("graphs.csv")
    require(len(tasks) == 50 and len(graphs) == 40 and meta["repeats"] == 5, "design")
    require({g["graph"] for g in graphs} == {g for g, _ in tasks}, "catalog")
    for graph in graphs:
        t = tasks[graph["graph"], "original"]
        for field in ("vertices", "expected", "category", "archive_sha256"):
            require(str(t[field]) == graph[field], (graph["graph"], field))

    samples = defaultdict(dict)
    for r in records("results.jsonl"):
        k = key(r)
        t = tasks[k[:2]]
        require(all(r[f] == t[f] for f in ("grammar", "graph_sha256", "grammar_sha256", "expected")), k)
        require(r["options"] == meta["commands"][k[2]][-1], k)
        require(r["repeat"] not in samples[k], k)
        if r["status"] == "ok":
            require(r["pairs"] == t["expected"] and r["solver_seconds"] > 0, k)
        samples[k][r["repeat"]] = r

    checks = {}
    for c in records("checks.jsonl"):
        k = key(c)
        require(k not in checks and c["status"] == "exact" and c["exit_code"] == 0, k)
        require(c["pairs_sha256"] == tasks[k[:2]]["pairs_sha256"], k)
        checks[k] = c
    rows = read("summary.csv")
    cells = {key(r): r for r in rows}
    design = {(g, m, v) for g, m in tasks for v in meta["commands"]}
    require(len(rows) == len(cells) == 1650 and set(cells) == design == set(samples), "coverage")
    require(set(checks) == {k for k, r in cells.items() if r["check"] == "exact"}, "pair exports")
    for k, cell in cells.items():
        runs = samples[k]
        require(set(runs) == set(range(1, 6)), k)
        errors = sorted({r["status"] for r in runs.values()} - {"ok"})
        require(cell["status"] == (",".join(errors) or "ok"), k)
        times = []
        for n, r in runs.items():
            value = cell[f"s{n}"]
            require((float(value) if value else None) == r["solver_seconds"], (k, n))
            if value:
                times.append(float(value))
        require(len(times) == int(cell["successful"]), k)
        if errors:
            require(k not in checks and not cell["mean_s"] and not cell["sd_s"], k)
            continue
        require(k in checks and len(times) == 5, k)
        # Python versions can round the final square root one floating point step apart.
        require(mean(times) == float(cell["mean_s"]) and
                isclose(stdev(times), float(cell["sd_s"]), rel_tol=1e-14), k)
        cell["seconds"] = mean(times)
    return graphs, cells


def pairs(cells, left, right, mode=None):
    for (g, m, v), a in cells.items():
        if v == left and (mode is None or m == mode):
            b = cells[g, m, right]
            if "seconds" in a and "seconds" in b:
                yield a["seconds"], b["seconds"]


def describe(label, data):
    values = list(data)
    before, after = map(sum, zip(*values))
    print(f"{label}: {sum(a > b for a, b in values)}/{len(values)} faster, "
          f"{before:.6f} -> {after:.6f} s, ratio {before / after:.4f}, "
          f"median {median(a / b for a, b in values):.4f}")


if __name__ == "__main__":
    graphs, cells = load()
    print(Counter(r["status"] for r in records("results.jsonl")))
    print(Counter(r["check"] for r in cells.values()))
    for mode in (None, "original", "rewritten"):
        describe(f"{mode} 0 vs -Am", pairs(cells, "0", "Am", mode))
    for k in [str(i) for i in range(32)] + ["Am"]:
        data = list(pairs(cells, "Am", k))
        if len(data) == 50:
            describe(f"-Am vs {k}", data)
    for i in range(5):
        bit = 1 << i
        describe(f"group {i+1}", (pair for mask in range(32) if not mask & bit
                                 for pair in pairs(cells, str(mask), str(mask | bit))))
    describe("grammars -Am", ((cells[g, "original", v]["seconds"], r["seconds"])
                              for (g, m, v), r in cells.items() if m == "rewritten" and v == "Am"))

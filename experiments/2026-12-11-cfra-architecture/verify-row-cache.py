"""Verify the bounded block cache study and reproduce timing tables from the saved evidence."""
import argparse
import json
from pathlib import Path
import runpy
from statistics import median

HERE = Path(__file__).resolve().parent
TAG = "row-cache"
SIDES = ("baseline", "candidate")
PASSES = ("paired", "control", "confirm")
REPEATS = dict(repeat="paired", extra="control", recheck="confirm")
RAW = runpy.run_path(str(HERE / "check-row-scan-elapsed.py"))["read_raw"]
HEADER = """| Граф | Пар запусков | Анализ до, с | После, с | Δ | Процесс до, с | После, с | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|"""


def require(test, label):
    if not test:
        raise ValueError(label)


def read(stage):
    prefix = "row-cache" if stage == "probe" else TAG
    return [json.loads(line) for line in (HERE / f"{prefix}-{stage}.jsonl").read_text().splitlines()]


def manifest(stage):
    return json.loads((HERE / f"{TAG}-{stage}-builds.json").read_text())


def group(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["graph"], []).append(row)
    return groups


def numbers(rows, key):
    return [median(r["variants"][k][key] for r in rows) for k in SIDES]


def affected(rows):
    slow = set()
    for graph, pairs in group(rows).items():
        for key in ("analysis_seconds", "wall_seconds"):
            a, b = numbers(pairs, key)
            if b - a >= max(0.05, 0.05 * a):
                slow.add(graph)
    return slow


def extract(folder):
    for stage in PASSES:
        for line in (folder / stage / "results.jsonl").read_text().splitlines():
            r = json.loads(line)
            g, i = r["graph"], r["pair"]
            values = {k: RAW(folder / stage / g / f"{i}-{k}", r["variants"][k]) for k in SIDES}
            print(json.dumps(dict(stage=stage, graph=g, pair=i, variants=values)))


def verify():
    ref = {r["graph"]: r for r in map(json.loads, (HERE / "row-scan-exact.jsonl").read_text().splitlines())}
    base_hash = [line.split()[0] for line in (HERE / "row-scan-installed.sha256").read_text().splitlines()]
    normal = manifest("paired")
    lazy = TAG == "row-cache-lazy"
    require(normal["source"].startswith("8374f54" if lazy else "dd9c49a"), "trial source")
    boundary = read("boundary")
    require(len(boundary) == 17 and {r["graph"] for r in boundary} == ref.keys(), "boundary")
    for row in boundary:
        a, b = [row["variants"][k] for k in SIDES]
        require(a["cudaMalloc"]["start_ns"] >= 0 and b["cudaMalloc"]["start_ns"] >= 0, "first allocation")
        event = b["cudaEventCreateWithFlags"]
        if lazy:
            require(event["start_ns"] >= b["cudaMalloc"]["start_ns"] + b["cudaMalloc"]["duration_ns"],
                    "expected late event")
        else:
            require(event["start_ns"] + event["duration_ns"] <= 0, "expected early event")
    binaries = normal["variants"]
    require([binaries["baseline"][k+"_sha256"] for k in ("binary", "library")] == base_hash, "base")
    require(len(ref) == 17, "reference catalog")
    tests = json.loads((HERE / f"{TAG}-tests.json").read_text())
    for name in ("base", "candidate", "installed"):
        if name == "installed" and name not in tests:
            continue
        d = tests[name]
        h = binaries["baseline" if name == "base" else "candidate"]["library_sha256"]
        require(d["sha256"] == h and d["passed"] == d["total"] == 178, name)
        for method, count in (("merge", 120), ("scan", 216)):
            require(d[method]["library_sha256"] == h and d[method]["checks"] == count, method)
            require(d[method]["cases"] == tests["base"][method]["cases"], method)
    require(tests["stream_test"].startswith("2048 cross-stream reads, 152 boundary checks OK"), "stream")
    if "installed" in tests:
        installed = [line.split()[0] for line in (HERE / f"{TAG}-installed.sha256").read_text().splitlines()]
        require(installed == [base_hash[0], binaries["candidate"]["library_sha256"]], "installed")
    probes = {r["graph"]: r for r in read("probe")}
    api = {r["graph"]: r["variants"] for r in read("api")}
    require(api.keys() == ref.keys() and len(probes) == 6, "profile set")
    if lazy:
        waits = read("waits")
        require(len(waits) == 17 and {r["graph"] for r in waits} == ref.keys(), "wait set")
        for r in waits:
            trace = api[r["graph"]]["candidate"]
            require(r["sqlite_sha256"] == trace["sqlite_sha256"], "wait trace")
            sync, = [v for k, v in trace["api"].items() if k.startswith("cudaStreamSynchronize_")]
            for k in ("calls", "ns"):
                require(sum(v[k] for v in r["previous"].values()) == sync[k], r["graph"])
        for k in ("calls", "ns"):
            print("Thrust fill", k, sum(r["previous"]["Thrust uninitialized_fill"][k] for r in waits))
    timings = {name: read(name) for name in PASSES}
    for repeat, stage in REPEATS.items():
        graphs = affected(timings[stage])
        if graphs:
            timings[repeat] = read(repeat)
            require(graphs == set(group(timings[repeat])), repeat)
    for followup in ("review1", "review2") if TAG == "row-cache" else ():
        timings[followup] = read(followup)
        require(set(group(timings[followup])) == affected(timings["control"]), followup)
    names = list(group(timings["paired"]))
    require(list(group(timings["control"])) == names[:-1][::-1] + ["gson"], "reverse order")
    for name, rows in {"exact": read("exact"), "profile": read("profile"), "extended": read("extended"), **timings}.items():
        builds = manifest(name)
        if name in timings:
            require(builds == normal, name)
        else:
            require(builds["baseline"]["source"].startswith("7ef1e0b"), "source")
            require(builds["candidate"]["source"] == normal["source"], "source")
            for side in SIDES:
                require(builds[side]["library_sha256"] == binaries[side]["library_sha256"], name)
        if name in PASSES or name == "exact":
            require(group(rows).keys() == ref.keys(), name)
        if name == "profile":
            require(group(rows).keys() == probes.keys(), name)
        if name == "extended":
            require(group(rows).keys() == ref.keys() - probes.keys(), name)
        for idx, (g, pairs) in enumerate(group(rows).items()):
            r = ref[g]
            require(len(pairs) == (2 if name in timings else 1), g)
            for i, row in enumerate(pairs):
                require(row["inputs"] == r["inputs"] and row["grammar"] == r["grammar"], g)
                if name in timings:
                    order = SIDES[::-1] if (idx + i) % 2 else SIDES
                    require(row["pair"] == i + 1 and tuple(row["order"]) == order, g)
                for k, v in row["variants"].items():
                    require(v["pairs"] == r["reference"]["pairs"], g)
                    if name not in timings:
                        for f in ("iterations", "storedpairs"):
                            require(v[f] == r["variants"]["candidate"][f], f)
                if name == "exact":
                    require(row["reference"]["answer_sha256"] == r["reference"]["answer_sha256"], g)
                    hashes = [p["sha256"] for a in (r, row) for p in a["reference"]["exports"]]
                    require(len(hashes) == 4 and len(set(hashes)) == 1, g)
                if name == "profile":
                    p = probes[g]
                    require(p["inputs"] == r["inputs"] and p["pairs"] == r["reference"]["pairs"], g)
                    require(p["variants"]["0"]["matched"] == p["old_count"], g)
                if name in ("profile", "extended"):
                    for k, v in row["variants"].items():
                        require(api[g][k]["peak"] == v["peak_tracked_cuda_bytes"], g)
                        for event, val in v["memory_and_sync_api"].items():
                            require(all(api[g][k]["api"][event][key] == x for key, x in val.items()), event)
                    a, b = [row["variants"][k] for k in SIDES]
                    require(a["bin_counter_copies_by_size"] == b["bin_counter_copies_by_size"], g)
                    require([[d["bytes"], d["calls"]] for d in a["d2h_by_size"]] ==
                            [[d["bytes"], d["calls"]] for d in b["d2h_by_size"]], g)
        print(name, len(rows), "OK")
    return timings

def profile():
    totals = {}
    api = {r["graph"]: r["variants"] for r in read("api")}
    probes = {r["graph"]: r["variants"]["16"]["hits"] for r in read("probe")}
    n = 0
    for name in ("profile", "extended"):
        print("stage", "api-" + name)
        print("| Граф | cudaMalloc | Попаданий | cudaStreamSynchronize | cudaDeviceSynchronize | D2H | Пик до, байт | Пик после, байт |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|")
        for r in read(name):
            g = r["graph"]
            def calls(prefix):
                return [sum(v["calls"] for event, v in api[g][k]["api"].items() if event.startswith(prefix+"_"))
                        for k in SIDES]
            malloc = calls("cudaMalloc")
            require(malloc == calls("cudaFree"), g)
            markers = calls("cudaEventRecord")
            hits = malloc[0] - malloc[1]
            require(markers[1] - markers[0] == hits, g)
            if g in probes:
                require(hits == probes[g], "Model mismatch " + g)
            sync = calls("cudaStreamSynchronize")
            device = calls("cudaDeviceSynchronize")
            d2h = [sum(t["calls"] for t in r["variants"][k]["d2h_by_size"]) for k in SIDES]
            peak = [api[g][k]["peak"] for k in SIDES]
            require(0 <= peak[1] - peak[0] <= (1 << 20), g)
            n += 1
            def pair(v):
                return f"{v[0]} → {v[1]}"
            print(f"| {g} | {pair(malloc)} | {hits} | {pair(sync)} | {pair(device)} | {pair(d2h)} | {peak[0]} | {peak[1]} |")
            for key, values in dict(malloc=malloc, sync=sync, device=device, d2h=d2h, markers=markers).items():
                totals[key] = [x+y for x, y in zip(totals.get(key, [0,0]), values)]
        print("stage", "totals-" + name)
        print(n, json.dumps(totals))

def collect(root, installed):
    def data(name):
        return json.loads((root / (name + ".json")).read_text())

    base = data("base-mxm")
    edge = (root / "edge.log").read_text().splitlines()
    require(len(edge) == 60 and all(l.endswith("True") for l in edge), "edge")
    report = dict(seed=base["seed"], matrix_checks=base["results"],
                  candidate_filter=data("candidate-witness"), candidate_edge=edge)
    for p, log in [("base", "basecheck"), ("candidate", "full"), ("installed", "finalize")]:
        if p == "installed" and not installed:
            continue
        tests = data(p + "-mxm")
        require(tests.pop("results") == base["results"] and tests["seed"] == base["seed"], p)
        require(data(p + "-witness") == report["candidate_filter"], p)
        if p != "candidate":
            require((root / (p + "-edge.log")).read_text().splitlines() == edge, p)
        tests.update(merge=data(p + "-merge"), scan=data(p + "-scan"))
        lines = (root / (log + ".log")).read_text().splitlines()
        tests["api"] = [l for l in lines if "exact " in l and "OK" in l]
        tests["status"] = next(json.loads(l) for l in lines if l.startswith('{"library"'))
        require(len(tests["api"]) == 2 and tests["status"]["sha256"] == tests["sha256"], p)
        if p != "base":
            stream = next(l for l in lines if "cross-stream reads" in l)
            require(report.setdefault("stream_test", stream) == stream, p)
        report[p] = tests
    print(json.dumps(report, indent=2))

def sensitivity(balanced):
    for mode in ("first-in-pair", "second-in-pair"):
        first = "baseline" if mode == "first-in-pair" else "candidate"
        subset = [r for r in balanced if r["order"][0] == first]
        table(mode, subset)
    remainder = [r for r in balanced if r["graph"] != "atom"]
    table("without-atom", remainder)
    for name in PASSES:
        table("without-atom-" + name, [r for r in read(name) if r["graph"] != "atom"])

def entry(a, b):
    return f"{a:.3f} | {b:.3f} | {b/a - 1:+.2%}".replace(".", ",")


def table(name, rows, secondary=False):
    print("stage", name)
    print(HEADER if not secondary else "| Граф | До, с | После, с | Δ по GNU time |\n|---|---:|---:|---:|")
    metrics = ["seconds"] if secondary else ["analysis_seconds", "wall_seconds"]
    totals = [[0.0, 0.0] for _ in metrics]
    for g, pairs in group(rows).items():
        values = [numbers(pairs, key) for key in metrics]
        if g != "gson":
            for sums, vals in zip(totals, values):
                for i in range(2):
                    sums[i] += vals[i]
        start = f"| {g} |" if secondary else f"| {g} | {len(pairs)} |"
        print(start, " | ".join(entry(*v) for v in values), "|")
    if totals[0][0]:
        print("| Сумма без gson |" if secondary else "| Сумма без gson | |",
              " | ".join(entry(*v) for v in totals), "|")


def main():
    global TAG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path, help="Local directory with raw GNU time reports")
    parser.add_argument("--lazy", action="store_true", help="Verify the delayed event variant")
    parser.add_argument("--collect", type=Path, help="Local directory with small test results")
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    if args.lazy:
        TAG = "row-cache-lazy"
    if args.collect:
        collect(args.collect, args.installed)
        return
    if args.extract:
        extract(args.extract)
        return
    sets = verify()
    profile()
    balanced = sum((sets[k] for k in PASSES), [])
    elapsed = read("elapsed")
    require(len(elapsed) == len(balanced) == 102, "GNU time")
    for x, y, stage in zip(balanced, elapsed, (s for s in PASSES for _ in sets[s])):
        require(y["stage"] == stage and x["graph"] == y["graph"] and x["pair"] == y["pair"], stage)
    for k, rows in sets.items():
        table(k, rows)
    table("balanced", balanced)
    table("all", sum(sets.values(), []))
    sensitivity(balanced)
    table("elapsed", elapsed, True)
    for k in PASSES:
        table("elapsed-" + k, [r for r in elapsed if r["stage"] == k], True)


if __name__ == "__main__":
    main()

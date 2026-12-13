"""Audit the small-merge output experiment. --extract reads local Nsight files."""
import argparse
import json
from pathlib import Path
from statistics import median
import runpy
import sqlite3

HERE = Path(__file__).resolve().parent
COMMON = runpy.run_path(str(HERE / "verify-row-cache.py"))
SIDES, PASSES, REPEATS = (COMMON[k] for k in ("SIDES", "PASSES", "REPEATS"))
require, group, table = (COMMON[k] for k in ("require", "group", "table"))
TAG = "merge-output"
BASE = "471a619bd9542ce7a3ab0b5bfcb2c7d5b2ff52dc"
TRIAL = "5ec9e176ef814f186458b55584d8323c97a41d53"


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def read(name):
    return lines(HERE / f"{TAG}-{name}.jsonl")


def manifest(name):
    return json.loads((HERE / f"{TAG}-{name}-builds.json").read_text())


def extract(root):
    analyze = runpy.run_path(str(HERE / "profile-row-cache.py"))["analyze"]
    for stage in ("profile", "extended"):
        for r in lines(root / stage / "results.jsonl"):
            g = r["graph"]
            variants = {}
            for k, v in r["variants"].items():
                path = root / stage / g / k / "cuda.sqlite"
                report = analyze(path, v)
                with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                    total, fills, count, emit = db.execute("""
                        SELECT count(*),sum(s.value LIKE '%__uninitialized_fill::functor%'),
                            sum(s.value LIKE '%mergeSmallRows<(bool)0%'),
                            sum(s.value LIKE '%mergeSmallRows<(bool)1%')
                        FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
                    """).fetchone()
                variants[k] = dict(report, kernels=total, fills=fills, count=count, emit=emit)
            print(json.dumps(dict(graph=g, variants=variants)), flush=True)


def profile(rows):
    reports = {r["graph"]: r["variants"] for r in read("api")}
    require(len(reports) == len(rows) == 17, "profile count")
    totals = [dict() for _ in SIDES]
    print("| Граф | Слияния | Заполнения | Ядра | Ожидания потока | cudaMalloc | D2H | Пик, байт |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        g = r["graph"]
        values = []
        for i, k in enumerate(SIDES):
            raw, data = r["variants"][k], reports[g][k]
            require(data["peak"] == raw["peak_tracked_cuda_bytes"], g)
            for api, entry in raw["memory_and_sync_api"].items():
                require(all(data["api"][api][key] == v for key, v in entry.items()), g)
            v = {name.split("_")[0]: entry["calls"] for name, entry in data["api"].items()}
            require(v["cudaMalloc"] == v["cudaFree"] and data["count"] == data["emit"], g)
            v.update({name: data[name] for name in ("fills", "kernels", "emit", "peak")})
            v["d2h"] = sum(x["calls"] for x in raw["d2h_by_size"])
            values.append(v)
            for name, n in v.items():
                prev = totals[i].get(name, 0)
                totals[i][name] = max(prev, n) if name == "peak" else prev + n
        a, b = values
        require(a["emit"] == b["emit"], g)
        for key in ("fills", "kernels", "cudaStreamSynchronize"):
            require(a[key] - b[key] == 2 * a["emit"], (g, key, a, b))
        print(f"| {g} | {a['emit']} |", " | ".join(
            f"{a[k]} → {b[k]}" if a[k] != b[k] else str(a[k])
            for k in ("fills", "kernels", "cudaStreamSynchronize", "cudaMalloc", "d2h", "peak")), "|")
    print(json.dumps(totals))
    return {g for g, sides in reports.items() if sides["baseline"]["emit"]}


def micro(builds):
    pairs = read("micro")
    require(len(pairs) == 6, "number of microbench pairs")
    samples = {}
    for i, pair in enumerate(pairs):
        require(pair["pair"] == i + 1 and tuple(pair["order"]) == (SIDES[::-1] if i % 2 else SIDES),
                "microbench order")
        for k in SIDES:
            record = pair["variants"][k]
            require(record["sha256"] == builds[k]["library_sha256"], k)
            for case in record["cases"]:
                label = (case["rows"], case["size"], case["overlap"])
                samples.setdefault(label, {side: [] for side in SIDES})[k].append(case["ns"] / case["calls"] / 1000)
    require(len(samples) == 6, "microbench coverage")
    print("| Строк | Элементов входа | Совпадение | До, мкс | После, мкс | Δ |")
    print("|---:|---:|---|---:|---:|---:|")
    for (rows, size, overlap), values in samples.items():
        require(all(len(values[k]) == 6 for k in SIDES), "incomplete sample")
        times = [median(values[k]) for k in SIDES]
        print(f"| {rows} | {size} | {'полное' if overlap else 'нет'} |", COMMON["entry"](*times), "|")


def audit(before_install):
    reference = {r["graph"]: r for r in lines(HERE / "row-cache-lazy-exact.jsonl")}
    require(len(reference) == 17, "graph set")
    exe, lib = [s.split()[0] for s in (HERE / "row-cache-lazy-installed.sha256").read_text().splitlines()]
    normal = manifest("paired")
    require(normal["source"] == TRIAL, "trial")
    builds = normal["variants"]
    require(builds["baseline"]["library_sha256"] == lib, "baseline")
    require(all(builds[k]["binary_sha256"] == exe for k in SIDES), "same executable")
    if not before_install:
        path = HERE / f"{TAG}-installed.sha256"
        installed = [line.split()[0] for line in path.read_text().splitlines()]
        require(installed == [exe, builds["candidate"]["library_sha256"]], "installed SHA256")
    tests = json.loads((HERE / f"{TAG}-tests.json").read_text())
    for name in (("base", "candidate") if before_install else ("base", "candidate", "installed")):
        sha = builds["baseline" if name == "base" else "candidate"]["library_sha256"]
        require(tests[name]["sha256"] == sha, name)
        for method in ("merge", "scan"):
            require(tests[name][method]["library_sha256"] == sha, name)
            require(tests[name][method]["cases"] == tests["base"][method]["cases"], method)
    timings = {name: read(name) for name in PASSES}
    for repeat, stage in REPEATS.items():
        slow = COMMON["affected"](timings[stage])
        if slow:
            timings[repeat] = read(repeat)
            require(set(group(timings[repeat])) == slow, repeat)
    for stage in ("review1", "review2"):
        timings[stage] = read(stage)
        require(set(group(timings[stage])) == {"xz", "luindex", "django", "xz_field_sensitive_alias"}, stage)
    names = list(group(timings["paired"]))
    require(list(group(timings["control"])) == names[:-1][::-1] + ["gson"], "reverse order")
    traces = []
    for name in ["exact", "profile", "extended", *timings]:
        rows = timings[name] if name in timings else read(name)
        if name in timings:
            require(manifest(name) == normal, name)
        else:
            for k, src in zip(SIDES, (BASE, TRIAL)):
                check = manifest(name)[k]
                require(check["source"] == src and check["library_sha256"] == builds[k]["library_sha256"], k)
        if name in PASSES or name == "exact":
            require(group(rows).keys() == reference.keys(), name)
        if name in ("profile", "extended"):
            traces.extend(rows)
        for i, (g, pairs) in enumerate(group(rows).items()):
            ref = reference[g]
            require(len(pairs) == (2 if name in timings else 1), g)
            for j, r in enumerate(pairs):
                require(r["inputs"] == ref["inputs"] and r["grammar"] == ref["grammar"], g)
                require(set(r["variants"]) == set(SIDES), g)
                if name in timings:
                    order = SIDES[::-1] if (i + j) % 2 else SIDES
                    require(r["pair"] == j + 1 and tuple(r["order"]) == order, g)
                for v in r["variants"].values():
                    require(v["pairs"] == ref["reference"]["pairs"], g)
                    if name not in timings:
                        for key in ("iterations", "storedpairs"):
                            require(v[key] == ref["variants"]["candidate"][key], g)
                if name == "exact":
                    require(r["reference"]["answer_sha256"] == ref["reference"]["answer_sha256"], g)
                    hashes = [p["sha256"] for t in (r, ref) for p in t["reference"]["exports"]]
                    require(len(hashes) == 4 and len(set(hashes)) == 1, g)
    require(group(traces).keys() == reference.keys(), "profile graph set")
    balanced = sum((timings[k] for k in PASSES), [])
    elapsed = read("elapsed")
    require(len(elapsed) == len(balanced) == 102, "GNU time")
    for x, y, stage in zip(balanced, elapsed, (s for s in PASSES for _ in timings[s])):
        require(y["stage"] == stage and x["graph"] == y["graph"] and x["pair"] == y["pair"], stage)
    for name, rows in timings.items():
        table(name, rows)
    table("balanced", balanced)
    table("reviews", timings["review1"] + timings["review2"])
    table("all", sum(timings.values(), []))
    table("without-two", [r for r in balanced if r["graph"] not in ("avrora", "unigraph_3")])
    for k in SIDES:
        table("first-" + k, [r for r in balanced if r["order"][0] == k])
    table("elapsed", elapsed, True)
    active = profile(traces)
    table("with-merge", [r for r in balanced if r["graph"] in active])
    micro(builds)
    phases = read("phases")
    require(len(phases) == 15 and len(group(phases)) == 5, "phase subset")
    print("Medians of host phases in ms")
    for g, items in group(phases).items():
        require([r["run"] for r in items] == [1, 2, 3], g)
        for r in items:
            require(r["library"] == lib and r["inputs"] == reference[g]["inputs"]
                    and r["pairs"] == reference[g]["reference"]["pairs"], g)
        print(g, *(round(median(r["ns"][k] for r in items) / 1e6, 2) for k in items[0]["ns"]))
    probe = read("first-init")
    require(len(probe) == 12, "initialization probe")
    for i, r in enumerate(probe):
        require(r["library"] == lib and r["pair"] == i // 2 + 1 and
                r["preinit"] == bool((i // 2 + i) % 2) and r["total_ns"] == r["driver_ns"] + r["init_ns"],
                "driver probe")
    for flag in (False, True):
        sample = [r for r in probe if r["preinit"] == flag]
        print("preinit", flag, *(round(median(r[k] for r in sample) / 1e6, 2)
                                 for k in ("driver_ns", "init_ns", "total_ns")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--before-install", action="store_true")
    args = parser.parse_args()
    if args.extract:
        extract(args.extract)
    else:
        audit(args.before_install)

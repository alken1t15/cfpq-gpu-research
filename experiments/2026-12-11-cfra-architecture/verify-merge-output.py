"""Audit the small-merge or SpGEMM output experiment. --extract reads local Nsight files."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
import runpy
import sqlite3

HERE = Path(__file__).resolve().parent
COMMON = runpy.run_path(str(HERE / "verify-row-cache.py"))
SIDES, PASSES, REPEATS = (COMMON[k] for k in ("SIDES", "PASSES", "REPEATS"))
require, group, table = (COMMON[k] for k in ("require", "group", "table"))
ROWS = False
PRODUCT = False
TAG = "merge-output"
PREVIOUS = "row-cache-lazy"
BASE = "471a619bd9542ce7a3ab0b5bfcb2c7d5b2ff52dc"
TRIAL = "5ec9e176ef814f186458b55584d8323c97a41d53"


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def read(name):
    return lines(HERE / f"{TAG}-{name}.jsonl")


def manifest(name):
    return json.loads((HERE / f"{TAG}-{name}-builds.json").read_text())


def next_operation(kernel):
    """Classify the next submitted kernel, not necessarily a read of this array."""
    names = (("__uninitialized_fill::functor", "another_fill"),
             ("::classify<", "classify"),
             ("nsparse::count_nz_functor_t", "permute"),
             ("nsparse::count_nz_pwarp_row", "short"),
             ("SpVectorEWiseMultInverted", "difference"),
             ("SpDisjointMergeFunctor", "disjoint"),
             ("nsparse::merge_path_count", "merge_count"),
             ("nsparse::merge_path_fill", "merge_fill"),
             ("unique_merge_functor_t", "merge_setup"),
             ("__fill::functor", "fill"),
             ("SpVectorMatrixReduceFunctor", "reduce"),
             ("nsparse::count_nz_block_row_large", "global"),
             ("DeviceSegmentedRadixSortKernel", "global_sort"),
             ("probeRectanglesKernel", "probe"),
             ("mergeSmallRows", "small_merge"))
    return next((label for text, label in names if text in (kernel or "")), "other")


def next_writer(path, expected):
    """Wait after a fill followed by an output writer, in host submission order."""
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected, str(path))
    sql = runpy.run_path(str(HERE / "cache-fill-timeline.py"))["SQL"]
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        events = db.execute(sql).fetchall()
    result = {}
    if ROWS:
        for a, b, start, end, kernel in events:
            stats = result.setdefault(next_operation(kernel), [0, 0, 0])
            stats[0] += 1
            stats[1] += b - a
            stats[2] += max(0, min(b, end) - max(a, start))
        return result
    for key in ("fill_nz_pwarp_row", "fill_nz_block_row", "filter_hash_table"):
        waits = [b - a for a, b, _, _, n in events if "nsparse::" + key + "<" in (n or "")]
        result[key] = [len(waits), sum(waits)]
    return result


def prior(root):
    for r in lines(HERE / ("product-output-api.jsonl" if ROWS else "merge-output-api.jsonl")):
        g = r["graph"]
        path, = root.glob(f"*/{g}/candidate/cuda.sqlite")
        print(json.dumps(dict(graph=g, **next_writer(path, r["variants"]["candidate"]["sqlite_sha256"]))))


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
                if PRODUCT:
                    report["next_writer"] = next_writer(path, report["sqlite_sha256"])
                variants[k] = dict(report, kernels=total, fills=fills, count=count, emit=emit)
            print(json.dumps(dict(graph=g, variants=variants)), flush=True)


def profile(rows):
    reports = {r["graph"]: r["variants"] for r in read("api")}
    require(len(reports) == len(rows) == 17, "profile count")
    totals = [dict() for _ in SIDES]
    if PRODUCT:
        predicted = {r.pop("graph"): r for r in read("prior")}
        require(predicted.keys() == reports.keys(), "prior graphs")
    operation = "Заполнений до записи" if PRODUCT else "Слияния"
    if ROWS:
        operation = "Убрано ожиданий"
    print(f"| Граф | {operation} | Заполнения | Ядра | Ожидания потока | cudaMalloc | D2H | Пик, байт |")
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
        removed = 2 * a["emit"]
        if PRODUCT:
            before, after = [reports[g][k]["next_writer"] for k in SIDES]
            require({k: v[0] for k, v in predicted[g].items()} == {k: v[0] for k, v in before.items()}, g)
            if ROWS:
                # The same kernels are submitted. Count the disappeared waits in
                # all classes, retaining any ambiguous neighbouring launches.
                removed = sum(v[0] for v in before.values()) - sum(v[0] for v in after.values())
                require(sum(v[0] for v in before.values()) == a["fills"], g)
                require(removed > 0 and a["cudaStreamSynchronize"] - b["cudaStreamSynchronize"] == removed, g)
                require(all(a[k] == b[k] for k in set(a) - {"cudaStreamSynchronize"}), (g, a, b))
            else:
                removed = sum(v[0] for v in before.values())
                require(not any(v[0] for v in after.values()), (g, after))
                require(all(a[k] == b[k] for k in set(a) - {"fills", "kernels", "cudaStreamSynchronize"}), g)
        if not ROWS:
            for key in ("fills", "kernels", "cudaStreamSynchronize"):
                require(a[key] - b[key] == removed, (g, key, a, b))
        print(f"| {g} | {removed if PRODUCT else a['emit']} |", " | ".join(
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
            if PRODUCT:
                require([(x["rows"], x["size"], x["overlap"]) for x in record["cases"]]
                        == runpy.run_path(str(HERE / "bench-merge-output.py"))["PRODUCTS"], "micro cases")
            for case in record["cases"]:
                label = (case["rows"], case["size"], case["overlap"])
                samples.setdefault(label, {side: [] for side in SIDES})[k].append(case["ns"] / case["calls"] / 1000)
    require(len(samples) == 6, "microbench coverage")
    print("| Строк | Длина строки B | Дубликаты | До, мкс | После, мкс | Δ |" if PRODUCT else
          "| Строк | Элементов входа | Совпадение | До, мкс | После, мкс | Δ |")
    print("|---:|---:|---|---:|---:|---:|")
    for (rows, size, overlap), values in samples.items():
        require(all(len(values[k]) == 6 for k in SIDES), "incomplete sample")
        times = [median(values[k]) for k in SIDES]
        print(f"| {rows} | {size} | {'полное' if overlap else 'нет'} |", COMMON["entry"](*times), "|")


def audit(before_install):
    reference = {r["graph"]: r for r in lines(HERE / f"{PREVIOUS}-exact.jsonl")}
    require(len(reference) == 17, "graph set")
    exe, lib = [s.split()[0] for s in (HERE / f"{PREVIOUS}-installed.sha256").read_text().splitlines()]
    normal = manifest("paired")
    require(normal["source"] == TRIAL, "trial")
    builds = normal["variants"]
    require(builds["baseline"]["library_sha256"] == lib, "baseline")
    require(all(builds[k]["binary_sha256"] == exe for k in SIDES), "same executable")
    if not before_install:
        path = HERE / f"{TAG}-installed.sha256"
        installed = [line.split()[0] for line in path.read_text().splitlines()]
        require(installed == [exe, builds["candidate"]["library_sha256"]], "installed SHA256")
    if PRODUCT:
        for side, prefix in zip(SIDES, ("base", "candidate")):
            saved = (HERE / f"{TAG}-{prefix}.sha256").read_text().splitlines()
            require(saved[1].split()[0] == builds[side]["library_sha256"], prefix)
        coverage = json.loads((HERE / f"{TAG}-coverage.json").read_text())
        require(coverage["base-source.txt"] == BASE and coverage["trial-source.txt"] == TRIAL, "source")
        if ROWS:
            require(coverage["coverage.log"].startswith("228 prepared products and row counts"), "prepared")
        require("456 products passed" in coverage["coverage.log"] and
                coverage["coverage.log"] == coverage["fallback.log"] and
                coverage["coverage-merge.log"].startswith("140 full CSR checks passed"), "coverage")
    tests = json.loads((HERE / f"{TAG}-tests.json").read_text())
    for name in (("base", "candidate") if before_install else ("base", "candidate", "installed")):
        sha = builds["baseline" if name == "base" else "candidate"]["library_sha256"]
        require(tests[name]["sha256"] == sha, name)
        for method in ("merge", "scan"):
            require(tests[name][method]["library_sha256"] == sha, name)
            require(tests[name][method]["cases"] == tests["base"][method]["cases"], method)
        if PRODUCT:
            require(tests[name]["passed"] == tests[name]["total"] == 178, name)
            require(tests[name]["merge"]["checks"] == 120 and tests[name]["scan"]["checks"] == 216, name)
    if PRODUCT:
        require(tests["stream_test"].startswith("2048 cross-stream reads, 152 boundary checks OK"), "stream")
    timings = {name: read(name) for name in PASSES}
    for repeat, stage in REPEATS.items():
        slow = COMMON["affected"](timings[stage])
        if slow:
            timings[repeat] = read(repeat)
            require(set(group(timings[repeat])) == slow, repeat)
    if PRODUCT:
        # Review every graph that triggered a repeat, and any newly slow graph
        # after pooling the three balanced sweeps. Keep the primary set fixed.
        pooled = sum((timings[k] for k in PASSES), [])
        chosen = COMMON["affected"](pooled)
        for stage in PASSES:
            chosen.update(COMMON["affected"](timings[stage]))
        selection = [g for g in group(pooled) if g in chosen]
    for stage in ("review1", "review2"):
        if ROWS and not selection:
            continue
        timings[stage] = read(stage)
        if PRODUCT:
            expected = selection if stage == "review1" else selection[::-1]
            require(list(group(timings[stage])) == expected, (stage, expected))
        else:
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
    if "review1" in timings:
        table("reviews", timings["review1"] + timings["review2"])
    table("all", sum(timings.values(), []))
    if ROWS:
        # A fixed second sample for graphs still above both regression thresholds.
        original = group(sum(timings.values(), []))
        slow = COMMON["affected"](sum(timings.values(), []))
        chosen = [g for g in original if g in slow]
        extra = read("stability")
        require(len(chosen) == 2 and len(extra) == 6 * 2 * len(chosen), "additional sweeps")
        for i, r in enumerate(extra):
            sweep, offset = divmod(i, 2 * len(chosen))
            index, pair = divmod(offset, 2)
            g = (chosen[::-1] if sweep % 2 else chosen)[index]
            require(r["graph"] == g and r["pair"] == pair + 1 and
                    tuple(r["order"]) == (SIDES[::-1] if (index + pair) % 2 else SIDES), g)
            require(r["inputs"] == reference[g]["inputs"] and r["grammar"] == reference[g]["grammar"], g)
            require(all(r["variants"][k]["pairs"] == reference[g]["reference"]["pairs"] for k in SIDES), g)
        table("stability", extra)
        table("repeated", [r for g in chosen for r in original[g]] + extra)
    if not PRODUCT:
        table("without-two", [r for r in balanced if r["graph"] not in ("avrora", "unigraph_3")])
    for k in SIDES:
        table("first-" + k, [r for r in balanced if r["order"][0] == k])
    table("elapsed", elapsed, True)
    active = profile(traces)
    micro(builds)
    if PRODUCT:
        # Does the change still help if the largest single gain is left out?
        for key in ("analysis_seconds", "wall_seconds"):
            medians = {g: COMMON["numbers"](pairs, key)
                       for g, pairs in group(balanced).items() if g != "gson"}
            largest = max(medians, key=lambda g: medians[g][0] - medians[g][1])
            remaining = [sum(v[i] for g, v in medians.items() if g != largest) for i in range(2)]
            print(key, "wins", sum(b < a for a, b in medians.values()), "of", len(medians),
                  "median relative change", f"{median(b/a-1 for a, b in medians.values()):+.2%}",
                  "excluding", largest, COMMON["entry"](*remaining))
            for stage in (*PASSES, "balanced"):
                pairs = timings[stage] if stage in timings else balanced
                delta = [r["variants"]["candidate"][key] - r["variants"]["baseline"][key]
                         for r in pairs if r["graph"] != "gson"]
                print(stage, key, "pair wins", sum(v < 0 for v in delta), "of", len(delta),
                      "median B-A (s)", round(median(delta), 4))
        for stage, sample in [("balanced", balanced), ("all", sum(timings.values(), []))]:
            print(stage, "within-pair median B-A (s), wins out of pairs")
            for g, pairs in group(sample).items():
                stats = []
                for key in ("analysis_seconds", "wall_seconds"):
                    diff = [r["variants"]["candidate"][key] - r["variants"]["baseline"][key] for r in pairs]
                    stats.append((round(median(diff), 4), sum(v < 0 for v in diff), len(diff)))
                print(g, *stats)
        return
    table("with-merge", [r for r in balanced if r["graph"] in active])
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
    parser.add_argument("--prior", type=Path, help="Local folder with previous merge-output traces")
    parser.add_argument("--product", action="store_true", help="Audit the SpGEMM experiment")
    parser.add_argument("--rows", action="store_true", help="Audit the SpGEMM row-initialization experiment")
    args = parser.parse_args()
    if args.rows:
        PRODUCT = ROWS = True
        PREVIOUS, TAG = "product-output", "product-rows"
        BASE = "811a9e857ec64eaf9576e9ced7e207c581edd431"
        TRIAL = "b7aca67a3c70b5bdb59cfc9b808fb269204841ec"
    elif args.product:
        PRODUCT = True
        PREVIOUS, TAG = TAG, "product-output"
        BASE = "29c939c3148cb606fadc8c666c5f86c745a496df"
        TRIAL = "efb9c3b385c4904735970aec5c47b38aa9c1cfa3"
    if args.prior:
        prior(args.prior)
    elif args.extract:
        extract(args.extract)
    else:
        audit(args.before_install)

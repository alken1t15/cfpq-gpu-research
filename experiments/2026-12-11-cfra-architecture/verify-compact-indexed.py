"""Recheck the recorded start relations, inputs, paired orders, timings and CUDA statistics."""
from pathlib import Path
import json
from statistics import median

HERE = Path(__file__).resolve().parent
TAG = "compact-indexed"
SIDES = ("baseline", "candidate")
PASSES = ("paired", "control", "confirm")
BASE = "eeec1ecfd50dd5fe8ca1bced01319cb5b81198fa"
TRIAL = "2670da23bf2a6db528024876e450bd04a0a3e54c"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def rows(stage, tag=TAG):
    return [json.loads(line) for line in (HERE / f"{tag}-{stage}.jsonl").read_text().splitlines()]


def manifest(stage):
    return json.loads((HERE / f"{TAG}-{stage}-builds.json").read_text())


def group(data):
    grouped = {}
    for r in data:
        grouped.setdefault(r["graph"], []).append(r)
    return grouped


def med(data, field, keys=SIDES):
    return [median(r["variants"][k][field] for r in data) for k in keys]


def affected(data):
    result = set()
    for graph, pairs in group(data).items():
        for key in ("analysis_seconds", "wall_seconds"):
            a, b = med(pairs, key)
            if b - a >= max(0.05, 0.05 * a):
                result.add(graph)
    return result


def sums(data, exclude=("gson",)):
    result = []
    for field in ("analysis_seconds", "wall_seconds"):
        a, b = map(sum, zip(*(med(v, field) for g, v in group(data).items() if g not in exclude)))
        result.extend((a, b, (1 - b/a)*100))
    return [round(n, 4) for n in result]


def sha(tag):
    return [r.split()[0] for r in (HERE / f"{tag}-installed.sha256").read_text().splitlines()]


def calls(v, name):
    return v["memory_and_sync_api"][name + "_v3020"]["calls"]


def profile(v):
    return [*(calls(v, key) for key in ("cudaMalloc", "cudaFree", "cudaStreamSynchronize", "cudaDeviceSynchronize")),
            sum(k["calls"] for k in v["d2h_by_size"]), sum(k["calls"] * k["bytes"] for k in v["d2h_by_size"]),
            round(v["peak_tracked_cuda_bytes"] / 2**20, 2)]


def catalog():
    ref = {r["graph"]: r for r in rows("exact", "product-rows")}
    require(len(ref) == 17, "reference catalog")
    norm = manifest("paired")
    require(norm["source"] == TRIAL, "trial source")
    for side, tag in zip(SIDES, ("product-rows", TAG)):
        b = norm["variants"][side]
        require([b[k + "_sha256"] for k in ("binary", "library")] == sha(tag), side)
    require(sha(TAG)[1] == sha("product-rows")[1], "cuBool")
    original = group(rows("exact"))
    time = {s: rows(s) for s in PASSES}
    names = list(group(time["paired"]))
    require(names[-1] == "gson" and list(group(time["control"])) == names[:-1][::-1] + ["gson"], "reverse")
    for stage, extra in zip(PASSES, ("repeat", "extra", "recheck")):
        print(stage, sums(time[stage]), "slow", sorted(affected(time[stage])))
        slow = affected(time[stage])
        if slow:
            time[extra] = rows(extra)
            require(group(time[extra]).keys() == slow, extra)
    balanced = sum((time[k] for k in PASSES), [])
    for stage in ("review1", "review2"):
        if (HERE / f"{TAG}-{stage}.jsonl").exists():
            time[stage] = rows(stage)
            require(group(time[stage]).keys() == affected(balanced), stage)
    traces = {s: rows(s) for s in ("profile", "extended")}
    all_traces = sum(traces.values(), [])
    require(len(all_traces) == len(ref) and group(all_traces).keys() == ref.keys(), "traces")
    for stage, data in {"exact": rows("exact"), **time, **traces}.items():
        m = manifest(stage)
        if stage in time:
            require(m == norm, stage)
        else:
            for k, revision in zip(SIDES, (BASE, TRIAL)):
                require(m[k]["source"] == revision and m[k]["library_sha256"] == sha(TAG)[1], stage)
        if stage in PASSES or stage == "exact":
            require(group(data).keys() == ref.keys(), stage)
        for i, (g, pairs) in enumerate(group(data).items()):
            require(len(pairs) == (2 if stage in time else 1), g)
            old = ref[g]
            for j, r in enumerate(pairs):
                require(all(r[k] == old[k] for k in ("inputs", "grammar")), g)
                for k, v in r["variants"].items():
                    require(v["pairs"] == old["reference"]["pairs"], g)
                    if stage in traces:
                        exact = original[g][0]["variants"][k]
                        require(all(v[f] == exact[f] for f in ("iterations", "storedpairs")), g)
                        require(v["peak_tracked_cuda_bytes"] > 0, g)
                require(set(r["variants"]) == set(SIDES), g)
                if stage in time:
                    order = SIDES[::-1] if (i+j) % 2 else SIDES
                    require(r["pair"] == j+1 and tuple(r["order"]) == order, g)
                if stage == "exact":
                    require(r["reference"]["answer_sha256"] == old["reference"]["answer_sha256"], g)
                    hashes = [x["sha256"] for a in (old, r) for x in a["reference"]["exports"]]
                    require(len(hashes) == 4 and len(set(hashes)) == 1, g)
    all_rows = sum(time.values(), [])
    print("timed pairs", len(all_rows), "balanced", sums(balanced), "all", sums(all_rows))
    print("balanced slow", sorted(affected(balanced)), "all slow", sorted(affected(all_rows)))
    for g, pairs in group(balanced).items():
        more = group(all_rows)[g]
        print(g, len(more), *[round(n, 4) for k in ("analysis_seconds", "wall_seconds") for n in med(pairs, k)],
              "with repeats", *[round(n, 4) for n in med(more, "wall_seconds")])
    for side in SIDES:
        stats = [profile(r["variants"][side]) for r in all_traces]
        print(side, "malloc/free/stream/device/D2H calls/bytes and max MiB",
              *map(sum, list(zip(*stats))[:-1]), max(v[-1] for v in stats))
    for r in all_traces:
        print(r["graph"], *[profile(r["variants"][k]) for k in SIDES])
    return balanced, all_rows, all_traces


def large():
    old = {r["graph"]: r for k in ("main", "extra") for r in rows(k, "large-java-name")}
    cpu = {r["graph"]: r for k in ("verify-main", "verify-extra") for r in rows(k, "large-java-name")}
    exact = {}
    counts = json.loads((HERE / f"{TAG}-synthetic.json").read_text())
    require(len(counts) == 20 and counts["recursive"]["pairs"] == 41 and counts["cross"]["pairs"] == 0,
            "synthetic cases")
    for stage in ("large", "largeprofile"):
        m = manifest(stage)
        require(m["source"] == TRIAL and m["cuBool"] == sha(TAG)[1], stage)
        for r in rows(stage):
            g = r["graph"]
            for k in ("grammar", "vertices", "input_edges", "cfra_graph", "cfg_bench_graph", "grammar_sha256",
                      "expected", "archive_sha256"):
                require(old[g][k] == r[k], g)
            if "error" in r:
                require(r["exit_code"] != 0 and stage == "large", g)
                print(g, r["error"][-140:])
                continue
            require(r["diagnostic"]["pairs"] == r["expected"], g)
            if stage == "large":
                ref = r["reference"]
                require(ref["pairs"] == r["expected"], g)
                if r["cpu_export_sha256"]:
                    require(cpu[g]["exports"]["cpu"] == ref["exports"][0]["sha256"], g)
                    require(cpu[g]["reference_sha256"] == ref["answer_sha256"], g)
                exact[g] = r
                print(g, r["expected"], r["plan"])
            else:
                require(r["plan"] == exact[g]["plan"], g)
                print(g, profile(r["profile"]))
    require({"tradebeans", "tradesoap", "jython"} <= exact.keys(), "large graphs")
    return exact


def fastmatrix(exact):
    stock = json.loads((HERE / "fastmatrix-product-rows-builds.json").read_text())
    prev = {r["graph"]: r for r in rows("paired", "fastmatrix-product-rows")}
    probes = {r["graph"]: r for r in rows("exact", "fastmatrix-product-rows")}
    catalog_exact = {r["graph"]: r for r in rows("exact")}
    for stage in ("cpu", "smallcpu"):
        m = manifest(stage)
        for k in ("cpu_source", "cpu", "libraries", "cpu_as_mib", "threads", "modes", "timeout"):
            require(m[k] == stock[k], k)
        require(m["gpu"] == sha(TAG)[0], stage)
        groups = group(rows(stage))
        require(list(groups) == m["graphs"], stage)
        if stage == "smallcpu":
            require(m["graphs"] == stock["graphs"], stage)
        total = [0, 0]
        wins = 0
        for i, (g, pairs) in enumerate(groups.items()):
            require(len(pairs) == 3, g)
            for j, r in enumerate(pairs):
                order = ["cpu", "gpu"]
                require(r["order"] == (order[::-1] if (i+j) % 2 else order), g)
                require(r["pair"] == j and r["phase"] == ("measure" if j else "warmup"), g)
                if stage == "cpu":
                    for field in ("cfra_graph", "cfg_bench_graph", "grammar_sha256", "grammar", "expected"):
                        require(r[field] == exact[g][field], g)
                    require(r["comparable"] and exact[g]["cpu_export_sha256"], g)
                    for x in r["variants"].values():
                        require(x["reference_match"] and x["pairs"] == r["expected"] and x["exit_code"] == 0, g)
                else:
                    ref = catalog_exact[g]["reference"]
                    require(r["hashes"] == prev[g]["hashes"] and r["grammar"] == prev[g]["grammar"], g)
                    require(r["expected"] == ref["pairs"] and probes[g]["status"] == "exact", g)
                    require(ref["exports"][0]["sha256"] == probes[g]["gpu_pairs_sha256"], g)
                    require(ref["answer_sha256"] == probes[g]["reference_sha256"], g)
                    for x in r["variants"].values():
                        require(x["ok"] and x["counts"] == [str(r["expected"])] and x["exit_code"] == 0, g)
            a, b = med(pairs[1:], "wall_seconds", ("cpu", "gpu"))
            print(g, round(a, 4), round(b, 4), round(a/b, 4))
            if g != "gson":
                total[0] += a
                total[1] += b
                wins += b < a
        print(stage, "total excluding gson", total, "CPU/GPU", total[0]/total[1], "GPU wins", wins)



def limits():
    previous = {r["graph"]: r for k in ("main", "extra") for r in rows(k, "large-java-name")}
    meta = manifest("outside")
    require(meta["gpu"] == sha(TAG)[0] and meta["libraries"] == manifest("cpu")["libraries"], "outside SHA")
    require(meta["timeout"] == 300, "outside timeout")
    data = rows("outside")
    require([r["graph"] for r in data] == meta["graphs"], "outside graph order")
    for r in data:
        g, gpu = r["graph"], r["gpu"]
        for k in ("vertices", "input_edges", "cfra_graph", "grammar_sha256", "expected", "archive_sha256"):
            require(r[k] == previous[g][k], g)
        require(gpu["timeout"] == (gpu["exit_code"] is None), g)
        if gpu["completed"]:
            require(gpu["exit_code"] == 0 and gpu["pairs"] is not None, g)
            if r["expected"] is not None:
                require(gpu["pairs"] == r["expected"] and gpu["reference_match"], g)
        else:
            require(gpu["exit_code"] != 0 and gpu["reference_match"] is not True, g)
        print(g, gpu["pairs"], gpu["exit_code"], gpu["timeout"], round(gpu["wall_seconds"], 3))
    tests = json.loads((HERE / f"{TAG}-tests.json").read_text())
    require(len(tests["cases"]) == 60 and all(s.endswith(" True") for s in tests["cases"]), "boundary checks")
    require(len({x["sha256"] for x in tests["edge"].values()}) == 1, "boundary hashes")
    require(tests["probe"]["flags"] == 1604 and len(tests["probe"]["cases"]) == 8, "probes")


if __name__ == "__main__":
    catalog()
    fastmatrix(large())
    limits()

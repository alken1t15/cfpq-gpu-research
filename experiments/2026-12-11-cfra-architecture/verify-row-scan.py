"""Cross-check the CSR row scan experiment, including reconstructed allocation counts."""
import json
from pathlib import Path
import sys
from statistics import median

HERE = Path(__file__).resolve().parent
SIDES = ("baseline", "candidate")


def read(name):
    return [json.loads(line) for line in (HERE / f"{name}.jsonl").read_text().splitlines()]


def require(test, label):
    if not test:
        raise ValueError(label)


def slow(stage):
    rows = read("row-scan-" + stage)
    selected = set()
    for graph in {r["graph"] for r in rows}:
        for key in ("analysis_seconds", "wall_seconds"):
            before, after = [median(r["variants"][k][key] for r in rows if r["graph"] == graph)
                             for k in SIDES]
            if after - before >= max(0.05, 0.05 * before):
                selected.add(graph)
    return selected


def main():
    old = {r["graph"]: r for r in read("small-merge-exact")}
    exact = {r["graph"]: r for r in read("row-scan-exact")}
    require(old.keys() == exact.keys() and len(old) == 17, "Reference catalog")
    hashes = [l.split()[0] for l in (HERE / "small-merge-installed.sha256").read_text().splitlines()]
    manifest = json.loads((HERE / "row-scan-paired-builds.json").read_text())
    normal = manifest["variants"]
    require([normal["baseline"][k + "_sha256"] for k in ("binary", "library")] == hashes, "Baseline")
    installed = [line.split()[0] for line in (HERE / "row-scan-installed.sha256").read_text().splitlines()]
    require(installed == [hashes[0], normal["candidate"]["library_sha256"]], "Installed versions")
    tests = json.loads((HERE / "row-scan-tests.json").read_text())
    for name, digest in (("base", hashes[1]), ("candidate", installed[1]), ("installed", installed[1])):
        suite = tests[name]
        require(suite["passed"] == suite["total"] == 178 and suite["sha256"] == digest, name)
        for method, count in (("merge", 120), ("scan", 216)):
            require(suite[method]["library_sha256"] == digest and suite[method]["checks"] == count, method)
            require(suite[method]["cases"] == tests["base"][method]["cases"], method)
    storage = {r["graph"]: r["variants"] for r in read("row-scan-storage")}
    prior = {r["graph"]: r["variants"]["candidate"] for r in read("row-scan-prior")}
    hashes = {r["graph"]: r["variants"]["candidate"]["sqlite_sha256"] for r in read("small-merge-storage")}
    require({g: r["sqlite_sha256"] for g, r in prior.items()} == hashes, "Prior trace identities")
    interrupted = read("row-scan-interrupted")
    require(len(interrupted) == 1, "interrupted pair count")
    row, = interrupted
    builds = json.loads((HERE / "row-scan-interrupted-builds.json").read_text())
    require(builds == manifest and row["pair"] == 1 and tuple(row["order"]) == SIDES, "interrupted")
    ref = old[row["graph"]]
    require(row["inputs"] == ref["inputs"] and row["grammar"] == ref["grammar"], "interrupted inputs")
    require(all(row["variants"][k]["pairs"] == ref["reference"]["pairs"] for k in SIDES), "interrupted pairs")
    optional = sys.argv[1:] or ["repeat", "control", "extra", "confirm", "recheck"]
    for stage in ["exact", "profile", "paired", *optional]:
        builds = json.loads((HERE / f"row-scan-{stage}-builds.json").read_text())
        timing = stage not in ("exact", "profile")
        if timing:
            require(builds == manifest, f"{stage}: binaries and source")
        else:
            require(builds["candidate"]["source"] == manifest["source"], f"{stage}: source")
            for side in SIDES:
                require(builds[side]["library_sha256"] == normal[side]["library_sha256"],
                        f"{stage}: {side} library")
        rows = read("row-scan-" + stage)
        graphs = {r["graph"] for r in rows}
        require(len(rows) == len(graphs) * (2 if timing else 1), stage)
        if stage in ("exact", "paired", "control", "confirm"):
            require(graphs == old.keys(), stage)
        if stage == "repeat":
            require(graphs == slow("paired"), stage)
        if stage == "extra":
            require(graphs == slow("control"), stage)
        if stage == "recheck":
            require(graphs == slow("confirm") | slow("control"), stage)
        if stage == "control":
            first = [r["graph"] for r in read("row-scan-paired")][::2]
            require([r["graph"] for r in rows][::2] == first[:-1][::-1] + first[-1:], "Control order")
        if stage == "profile":
            require(graphs == storage.keys() == prior.keys() and len(graphs) == 6, stage)
        for i, row in enumerate(rows):
            graph = row["graph"]
            ref = old[graph]
            require(ref["inputs"] == row["inputs"] and ref["grammar"] == row["grammar"], graph)
            if timing:
                require(row["pair"] == i % 2 + 1 and rows[i - i % 2]["graph"] == graph, graph)
                order = SIDES[::-1] if (i // 2 + i % 2) % 2 else SIDES
                require(tuple(row["order"]) == order, graph)
            for side in SIDES:
                v = row["variants"][side]
                require(v["pairs"] == ref["reference"]["pairs"], graph)
                if not timing:
                    target = ref["variants"]["candidate"]
                    for key in ("iterations", "storedpairs"):
                        require(v[key] == target[key], f"{graph}: {key}")
                if stage == "profile":
                    p = storage[graph][side]
                    malloc, = (m for name, m in v["memory_and_sync_api"].items() if name.startswith("cudaMalloc_"))
                    free, = (m for name, m in v["memory_and_sync_api"].items() if name.startswith("cudaFree_"))
                    require(malloc["calls"] == free["calls"], graph)
                    require(p["scans"] == prior[graph]["scans"], graph)
                    require(p["temporary"] <= p["scans"] and len(p["streams"]) == 1, graph)
                    require(v["bin_counter_copies_by_size"] ==
                            row["variants"]["baseline"]["bin_counter_copies_by_size"], graph)
                    require(v["classify_kernels"]["launches"] ==
                            row["variants"]["baseline"]["classify_kernels"]["launches"], graph)
            if stage == "profile":
                base, trial = [row["variants"][k] for k in SIDES]
                old_scan, new_scan = [storage[graph][k] for k in SIDES]
                require(old_scan["temporary"] == old_scan["scans"], graph)
                saved = old_scan["temporary"] - new_scan["temporary"]
                for key, delta in (("cudaDeviceSynchronize", 0), ("cudaStreamSynchronize", saved),
                                   ("cudaMalloc", saved - 1), ("cudaFree", saved - 1)):
                    counts = [next(m["calls"] for name, m in v["memory_and_sync_api"].items()
                                   if name.startswith(key + "_")) for v in (base, trial)]
                    require(counts[0] - counts[1] == delta, f"{graph}: {key}")
                require(trial["peak_tracked_cuda_bytes"] == base["peak_tracked_cuda_bytes"] + 8192, graph)
                copies = [sum(t["calls"] for t in v["d2h_by_size"]) for v in (base, trial)]
                require(copies[0] == copies[1], f"{graph}: readbacks")
            if stage == "exact":
                require(ref["reference"]["answer_sha256"] == row["reference"]["answer_sha256"], graph)
                digests = [p["sha256"] for entry in (ref, row) for p in entry["reference"]["exports"]]
                require(len(digests) == 4 and len(set(digests)) == 1, f"{graph}: pair coordinates")
        print(stage, len(rows), "records verified")


if __name__ == "__main__":
    main()

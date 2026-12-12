"""Cross-check the small CSR merge experiment, including reconstructed allocation counts."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SIDES = ("baseline", "candidate")


def read(name):
    return [json.loads(line) for line in (HERE / f"{name}.jsonl").read_text().splitlines()]


def require(test, label):
    if not test:
        raise ValueError(label)


def main():
    old = {r["graph"]: r for r in read("witness-exact")}
    exact = {r["graph"]: r for r in read("small-merge-exact")}
    require(old.keys() == exact.keys() and len(old) == 17, "Reference catalog")
    hashes = [l.split()[0] for l in (HERE / "small-merge-rebuilt.sha256").read_text().splitlines()]
    normal = json.loads((HERE / "small-merge-paired-builds.json").read_text())["variants"]
    require([normal["baseline"][k + "_sha256"] for k in ("binary", "library")] == hashes, "Baseline")
    storage = {r["graph"]: r["variants"] for r in read("small-merge-storage")}
    prior = {r["graph"]: r["variants"]["candidate"] for r in read("small-merge-prior")}
    hashes = {r["graph"]: r["variants"]["candidate"]["sqlite_sha256"] for r in read("witness-phases")}
    require({g: r["sqlite_sha256"] for g, r in prior.items()} == hashes, "Prior trace identities")
    for stage in ["exact", "profile", "paired", *sys.argv[1:]]:
        builds = json.loads((HERE / f"small-merge-{stage}-builds.json").read_text())
        timing = stage not in ("exact", "profile")
        if timing:
            require(builds["variants"] == normal, f"{stage}: binaries")
        else:
            for side in SIDES:
                require(builds[side]["library_sha256"] == normal[side]["library_sha256"],
                        f"{stage}: {side} library")
        rows = read("small-merge-" + stage)
        graphs = {r["graph"] for r in rows}
        require(len(rows) == len(graphs) * (2 if timing else 1), stage)
        if stage in ("exact", "paired", "control"):
            require(graphs == old.keys(), stage)
        if stage == "control":
            first = [r["graph"] for r in read("small-merge-paired")][::2]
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
                    require(p["allocations"] == malloc["calls"] == free["calls"], graph)
                    require(p["direct_groups"] + p["merge_groups"] == prior[graph]["merge_groups"], graph)
                    require(p["allocations"] + 3 * p["direct_groups"] == prior[graph]["allocations"], graph)
                    require(v["bin_counter_copies_by_size"] ==
                            row["variants"]["baseline"]["bin_counter_copies_by_size"], graph)
                    require(v["classify_kernels"]["launches"] ==
                            row["variants"]["baseline"]["classify_kernels"]["launches"], graph)
            if stage == "profile":
                base, trial = [row["variants"][k] for k in SIDES]
                direct = storage[graph]["candidate"]["direct_groups"]
                for key, delta in (("cudaDeviceSynchronize", 0), ("cudaStreamSynchronize", 7 * direct)):
                    counts = [next(m["calls"] for name, m in v["memory_and_sync_api"].items()
                                   if name.startswith(key + "_")) for v in (base, trial)]
                    require(counts[0] - counts[1] == delta, f"{graph}: {key}")
                copies = [sum(t["calls"] for t in v["d2h_by_size"]) for v in (base, trial)]
                require(copies[0] - copies[1] == direct, f"{graph}: readbacks")
            if stage == "exact":
                require(ref["reference"]["answer_sha256"] == row["reference"]["answer_sha256"], graph)
                digests = [p["sha256"] for entry in (ref, row) for p in entry["reference"]["exports"]]
                require(len(digests) == 4 and len(set(digests)) == 1, f"{graph}: pair coordinates")
        print(stage, len(rows), "records verified")


if __name__ == "__main__":
    main()

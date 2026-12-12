"""Check both sides of the witness experiment without assuming identical intermediates."""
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
    old = {r["graph"]: r for r in read("mixed-right-exact")}
    exact = {r["graph"]: r for r in read("witness-exact")}
    require(old.keys() == exact.keys() and len(old) == 17, "Reference catalog")
    hashes = [l.split()[0] for l in (HERE / "mixed-right-installed.sha256").read_text().splitlines()]
    normal = json.loads((HERE / "witness-paired-builds.json").read_text())["variants"]
    require([normal["baseline"][k + "_sha256"] for k in ("binary", "library")] == hashes, "Baseline")
    phases = {r["graph"]: r["variants"] for r in read("witness-phases")}
    for stage in ["exact", "profile", "paired", *sys.argv[1:]]:
        builds = json.loads((HERE / f"witness-{stage}-builds.json").read_text())
        timing = stage not in ("exact", "profile")
        if timing:
            require(builds["variants"] == normal, f"{stage}: binaries")
        else:
            for side in SIDES:
                require(builds[side]["library_sha256"] == normal[side]["library_sha256"],
                        f"{stage}: {side} library")
        rows = read("witness-" + stage)
        graphs = {r["graph"] for r in rows}
        require(len(rows) == len(graphs) * (2 if timing else 1), stage)
        if stage in ("exact", "paired"):
            require(graphs == old.keys(), stage)
        if stage == "profile":
            require(graphs == phases.keys() and len(graphs) == 6, stage)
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
                    target = (ref if side == "baseline" else exact[graph])["variants"]["candidate"]
                    for key in ("iterations", "storedpairs"):
                        require(v[key] == target[key], f"{graph}: {key}")
                if stage == "profile":
                    p = phases[graph][side]
                    counts = [p[k] for k in ("M x delta", "delta x M")]
                    require(sum(r["products"] for r in counts) == v["classify_kernels"]["launches"], graph)
                    require(sum(r["readbacks"] for r in counts) == sum(v["bin_counter_copies_by_size"].values()), graph)
                    require(all(0 <= r["empty"] <= r["products"] for r in counts), graph)
            if stage == "exact":
                require(ref["reference"]["answer_sha256"] == row["reference"]["answer_sha256"], graph)
                digests = [p["sha256"] for entry in (ref, row) for p in entry["reference"]["exports"]]
                require(len(digests) == 4 and len(set(digests)) == 1, f"{graph}: pair coordinates")
        print(stage, len(rows), "records verified")


if __name__ == "__main__":
    main()

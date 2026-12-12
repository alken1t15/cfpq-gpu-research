"""Cross-check mixed-right results against the row-bits reference and six traces."""
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
DIR = HERE.parents[1] / "data/flpq-all/architecture-2026-12-11/mixed-right"
ANALYZE = runpy.run_path(str(HERE / "profile-empty-products.py"))["analyze"]


def read(name):
    return [json.loads(line) for line in (HERE / f"{name}.jsonl").read_text().splitlines()]


def require(test, label):
    if not test:
        raise ValueError(label)


def main():
    variants = ("baseline", "candidate")
    reference = {r["graph"]: r for part in ("pairs", "rest")
                 for r in read(f"row-bits-exact-{part}")}
    normal = json.loads((HERE / "mixed-right-paired-builds.json").read_text())["variants"]
    for stage, count in (("exact", 17), ("paired", 34), ("repeat", 2), ("control", 18),
                         ("extra-1", 2), ("extra-2", 2), ("profile", 6)):
        builds = json.loads((HERE / f"mixed-right-{stage}-builds.json").read_text())
        timing = stage not in ("exact", "profile")
        if timing:
            require(builds["variants"] == normal, f"{stage}: binaries")
        else:
            for side in variants:
                require(builds[side]["library_sha256"] == normal[side]["library_sha256"],
                        f"{stage}: {side} library")
        rows = read("mixed-right-" + stage)
        require(len(rows) == count, stage)
        require(len({r["graph"] for r in rows}) == (count // 2 if timing else count), stage)
        for i, row in enumerate(rows):
            graph = row["graph"]
            ref = reference[graph]
            require(ref["inputs"] == row["inputs"] and ref["grammar"] == row["grammar"], graph)
            if timing:
                require(row["pair"] == i % 2 + 1 and rows[i - i % 2]["graph"] == graph, graph)
                order = variants[::-1] if (i // 2 + i % 2) % 2 else variants
                require(tuple(row["order"]) == order, graph)
            for side in variants:
                v = row["variants"][side]
                require(v["pairs"] == ref["reference"]["pairs"], graph)
                if not timing:
                    for key in ("iterations", "storedpairs"):
                        require(v[key] == ref["variants"]["candidate"][key], f"{graph}: {key}")
            if stage == "exact":
                require(ref["reference"]["answer_sha256"] == row["reference"]["answer_sha256"], graph)
                digests = [p["sha256"] for entry in (ref, row) for p in entry["reference"]["exports"]]
                require(len(digests) == 4 and len(set(digests)) == 1, f"{graph}: pair coordinates")
            if stage == "profile":
                summary = {}
                for side in variants:
                    path = DIR / "profile" / graph / side / "cuda.sqlite"
                    summary[side] = ANALYZE(path, row["variants"][side])
                for key in ("products", "empty_products"):
                    counts = [sum(v[t][key] for t in ("single", "batch")) for v in summary.values()]
                    require(counts[0] == counts[1], f"{graph}: {key}")
                print(json.dumps(dict(graph=graph, variants=summary)))


if __name__ == "__main__":
    main()

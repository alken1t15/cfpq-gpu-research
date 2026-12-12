"""Attribute each Boolean SpGEMM to the CPU launch phase, independently per round."""
import argparse
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

TRACE = runpy.run_path(str(Path(__file__).with_name("profile-empty-products.py")))
require = TRACE["require"]
PHASES = ["M x delta", "delta x M"]


def analyze(db, reference):
    spans = list(db.execute("""
        SELECT n.start, n.end, coalesce(n.text,s.value) AS label
        FROM NVTX_EVENTS n LEFT JOIN StringIds s ON s.id=n.textId
        WHERE label IN ('M x delta','delta x M') AND n.end IS NOT NULL
        ORDER BY n.start
    """))
    require([name for _, _, name in spans] == PHASES * reference["iterations"], "Missing phase")
    starts = [s for s, _, _ in spans]
    require(all(end <= start for (_, end, _), start in zip(spans, starts[1:])), "Overlapping phases")
    streams = [[] for _ in spans]
    for launch, event in TRACE["events"](db, timed=True):
        index = bisect_right(starts, launch) - 1
        if index >= 0 and launch < spans[index][1]:
            streams[index].append(event)
        else:
            # E.g. probe flags can have the same size as a counter array.
            require(event[0] == "copy", "Kernel outside both phases")
    result = {}
    sizes = Counter()
    for name in PHASES:
        groups = []
        for (_, _, phase), stream in zip(spans, streams):
            if phase == name and any(evt[0] != "copy" for evt in stream):
                groups.extend(TRACE["products"](stream))
        sizes.update(36 * g[0] for g in groups)
        result[name] = dict(products=sum(g[0] for g in groups), empty=sum(g[1] for g in groups),
                            classify_ns=sum(g[2] for g in groups), readbacks=len(groups),
                            readback_api_ns=sum(g[3] for g in groups))
    require(sizes == {int(k): v for k, v in reference["bin_counter_copies_by_size"].items()},
            "Counter histogram differs")
    for key, field in (("classify_ns", "ns"), ("products", "launches")):
        require(sum(p[key] for p in result.values()) == reference["classify_kernels"][field],
                f"Classification mismatch: {key}")
    require(sum(p["readback_api_ns"] for p in result.values()) ==
            sum(v["ns"] for v in reference["bin_counter_copy_runtime"].values()), "API time mismatch")
    count, queries, ns = db.execute("""
        SELECT count(*), coalesce(sum(k.gridX),0), coalesce(sum(k.end-k.start),0)
        FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.shortName
        WHERE s.value LIKE '%probeRectanglesKernel%'
    """).fetchone()
    result["filter"] = dict(launches=count, queries=queries, gpu_ns=ns,
                            plan_host_ns=reference["nvtx_host"].get("witness plan", {}).get("ns", 0),
                            probes_host_ns=reference["nvtx_host"].get("witness probes", {}).get("ns", 0))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    folder = parser.parse_args().profile
    for line in (folder / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        variants = {}
        for variant, metrics in row["variants"].items():
            path = folder / row["graph"] / variant / "cuda.sqlite"
            with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                data = analyze(db, metrics)
            with path.open("rb") as f:
                data["sqlite_sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
            variants[variant] = data
        print(json.dumps(dict(graph=row["graph"], variants=variants)), flush=True)


if __name__ == "__main__":
    main()

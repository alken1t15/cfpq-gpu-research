"""Split the saved Thrust waits by GPU timestamps. No new CUDA runs."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data/flpq-all/architecture-2026-12-11"
SQL = """
WITH runtime AS (
    SELECT r.start, r.end, s.value, lag(r.correlationId) OVER
        (PARTITION BY r.globalTid ORDER BY r.start) AS prev,
        min(CASE WHEN k.start IS NOT NULL THEN r.start END) OVER
        (PARTITION BY r.globalTid ORDER BY r.start ROWS BETWEEN 1 FOLLOWING AND UNBOUNDED FOLLOWING) AS nxt,
        r.globalTid, k.demangledName
    FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
    LEFT JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=r.correlationId
)
SELECT r.start, r.end, k.start, k.end, n.value
FROM runtime r JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=r.prev
JOIN StringIds s ON s.id=k.demangledName
LEFT JOIN runtime q ON q.start=r.nxt AND q.globalTid=r.globalTid
LEFT JOIN StringIds n ON q.demangledName=n.id
WHERE r.value LIKE 'cudaStreamSynchronize_%' AND s.value LIKE '%__uninitialized_fill::functor%'
ORDER BY r.start
"""


def load(name):
    lines = (HERE / (name + ".jsonl")).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def coverage(windows, events):
    """Intersection of disjoint windows with the union of sorted event intervals."""
    intervals = []
    for a, b in events:
        if intervals and a <= intervals[-1][1]:
            intervals[-1][1] = max(b, intervals[-1][1])
        else:
            intervals.append([a, b])
    j = total = 0
    for start, end in windows:
        while j < len(intervals) and intervals[j][1] <= start:
            j += 1
        i = j
        while i < len(intervals) and intervals[i][0] < end:
            a, b = intervals[i]
            total += min(end, b) - max(start, a)
            i += 1
    return total


def timeline(path, ref):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != ref["sqlite_sha256"]:
            raise ValueError(f"{path}: SHA256")
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        entries = db.execute(SQL).fetchall()
        waits = [row[:4] for row in entries]
        # Neighbours in the host submission order, not a proof of buffer identity.
        following = [row[4] or "" for row in entries]
        if any(a[1] > b[0] for a, b in zip(waits, waits[1:])):
            raise ValueError(f"{path}: overlapping waits")
        ns = sum(b - a for a, b, _, _ in waits)
        if ref["previous"]["Thrust uninitialized_fill"] != {"calls": len(waits), "ns": ns}:
            raise ValueError(f"{path}: wait totals")
        pre = [(a, min(b, x)) for a, b, x, _ in waits if a < x]
        before = sum(b - a for a, b in pre)
        during = sum(max(0, min(b, y) - max(a, x)) for a, b, x, y in waits)
        after = sum(max(0, b - max(a, y)) for a, b, _, y in waits)
        kernels = "SELECT start,end FROM CUPTI_ACTIVITY_KIND_KERNEL"
        activity = (kernels + " UNION ALL SELECT start,end FROM CUPTI_ACTIVITY_KIND_MEMCPY"
                    " UNION ALL SELECT start,end FROM CUPTI_ACTIVITY_KIND_MEMSET")
        busy = coverage(pre, db.execute(kernels + " ORDER BY start"))
        active = coverage(pre, db.execute(activity + " ORDER BY start"))
        if before + during + after != ns or not 0 <= busy <= active <= before:
            raise ValueError(f"{path}: interval accounting")
        return dict(waits=len(waits), wait_ns=ns, before_ns=before, kernel_before_ns=busy,
                    copy_or_set_only_before_ns=active-busy, uncovered_before_ns=before-active,
                    during_ns=during, after_ns=after,
                    next_merge_emit=sum("mergeSmallRows<(bool)1" in name for name in following),
                    next_merge_count=sum("mergeSmallRows<(bool)0" in name for name in following),
                    next_product_emit=sum("nsparse::fill_nz_pwarp_row<" in name for name in following))


def paired_times(graph, rows):
    times = []
    for r in rows:
        if r["graph"] != graph or r["phase"] != "measure":
            continue
        folder = DATA / "fastmatrix-row-cache-lazy" / graph / f"{r['pair']}-gpu"
        text = (folder / "stdout").read_text()
        if int(re.search(r"#SEdges: (\d+)", text)[1]) != r["expected"]:
            raise ValueError(graph)
        cpu, gpu = (r["variants"][k]["wall_seconds"] for k in ("cpu", "gpu"))
        analysis = float(re.search(r"AnalysisTime: ([\d.]+)", text)[1])
        times.append([cpu, gpu, analysis, gpu-analysis])
    if not times:
        return None
    if len(times) != 2:
        raise ValueError(graph)
    return dict(zip(("cpu_s", "gpu_s", "analysis_s", "outside_s"), map(median, zip(*times))))


def main():
    refs = {r["graph"]: r for r in load("row-cache-lazy-waits")}
    rows = load("fastmatrix-row-cache-lazy-paired")
    for stage in ("profile", "extended"):
        for r in load("row-cache-lazy-" + stage):
            g = r["graph"]
            path = DATA / "row-cache-lazy" / stage / g / "candidate/cuda.sqlite"
            split = timeline(path, refs.pop(g))
            print(json.dumps(dict(graph=g, profile=split, paired=paired_times(g, rows))))
    if refs:
        raise ValueError("Incomplete profile set")


if __name__ == "__main__":
    main()

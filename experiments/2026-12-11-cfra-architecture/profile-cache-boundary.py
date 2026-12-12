"""Locate first allocation and event creation relative to the CFRA solve range."""
import json
from pathlib import Path
import sqlite3
import sys

root = Path(sys.argv[1])
for stage in ("profile", "extended"):
    for line in (root / stage / "results.jsonl").read_text().splitlines():
        task = json.loads(line)
        g = task["graph"]
        result = {}
        for k in ("baseline", "candidate"):
            path = root / stage / g / k / "cuda.sqlite"
            with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                start, end = db.execute("""
                    SELECT n.start, n.end FROM NVTX_EVENTS n LEFT JOIN StringIds s ON s.id=n.textId
                    WHERE coalesce(n.text,s.value)='CFRA solve' AND n.end IS NOT NULL
                """).fetchone()
                metrics = dict(solve_ns=end-start)
                for api in ("cudaMalloc", "cudaEventCreateWithFlags"):
                    record = db.execute("""
                        SELECT r.start,r.end FROM CUPTI_ACTIVITY_KIND_RUNTIME r
                        JOIN StringIds s ON r.nameId=s.id WHERE s.value GLOB ?
                        ORDER BY r.start LIMIT 1
                    """, (api + "_*",)).fetchone()
                    if record:
                        a, b = record
                        metrics[api] = dict(start_ns=a-start, duration_ns=b-a)
                result[k] = metrics
        print(json.dumps(dict(graph=g, variants=result)))

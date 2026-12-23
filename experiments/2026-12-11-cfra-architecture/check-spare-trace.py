"""Count immediate releases after a memory check on the oversized return path."""
import json
from pathlib import Path
import sqlite3
import sys

w = Path(sys.argv[1])
for graph in ("apache", "jackson", "jython", "tradebeans"):
    path = w / "profiles" / graph / "new" / "cuda.sqlite"
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        calls = list(db.execute("""
            WITH ordered AS (
                SELECT s.value AS api,
                       lead(s.value) OVER (PARTITION BY r.globalTid ORDER BY r.start) AS following
                FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON r.nameId=s.id
            )
            SELECT following FROM ordered WHERE api LIKE 'cudaMemGetInfo%'
        """))
    print(json.dumps(dict(graph=graph, checks=len(calls),
                          immediate_free=sum((api or "").startswith("cudaFree_") for api, in calls))))

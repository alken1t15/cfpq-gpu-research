"""Separate classifier device duration from measured host launch time in Nsight traces."""
import json
from pathlib import Path
import sqlite3
import sys

for line in (Path(sys.argv[1]) / "results.jsonl").read_text().splitlines():
    entry = json.loads(line)
    for variant, metrics in entry["variants"].items():
        trace = (Path(sys.argv[1]) / entry["graph"] / variant / "cuda.sqlite").resolve()
        with sqlite3.connect(trace.as_uri() + "?mode=ro", uri=True) as db:
            begin, end = db.execute("""
                SELECT n.start, n.end FROM NVTX_EVENTS n LEFT JOIN StringIds s ON s.id=n.textId
                WHERE coalesce(n.text,s.value)='CFRA solve' AND n.end IS NOT NULL
            """).fetchone()
            rows = db.execute("""
                SELECT s.value LIKE '%classify_batch%', count(*),
                       sum(k.gridX*k.gridY*k.gridZ),sum(k.end-k.start),sum(r.end-r.start)
                FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
                JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId=k.correlationId
                WHERE k.start>=? AND k.end<=? AND s.value LIKE '%kernel_call_impl%'
                    AND s.value LIKE '%count_nz_functor_t%classify%'
                GROUP BY 1 ORDER BY 1
            """, (begin,end)).fetchall()
        groups = [dict(batch=bool(batch), calls=n, blocks=blocks, device_ns=ns, runtime_ns=host)
                  for batch,n,blocks,ns,host in rows]
        if sum(g["calls"] for g in groups) != metrics["classify_kernels"]["launches"]:
            raise ValueError(f"Unmatched classifier kernels in {trace}")
        print(json.dumps(dict(graph=entry["graph"], variant=variant, groups=groups)))

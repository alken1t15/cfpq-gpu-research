"""Summarize activity and intervals from one Nsight Systems SQLite export."""
import json
from pathlib import Path
import sqlite3
import sys

trace = Path(sys.argv[1]).resolve()
tables = {
    "kernels": "CUPTI_ACTIVITY_KIND_KERNEL",
    "copies": "CUPTI_ACTIVITY_KIND_MEMCPY",
    "memset": "CUPTI_ACTIVITY_KIND_MEMSET",
}


def intervals(db, kinds):
    query = " UNION ALL ".join(f"SELECT start, end FROM {tables[kind]}" for kind in kinds)
    elapsed = current_start = current_end = 0
    for start, end in db.execute(query + " ORDER BY start, end"):
        if start > current_end:
            elapsed += current_end - current_start
            current_start = start
        current_end = max(current_end, end)
    return elapsed + current_end - current_start


with sqlite3.connect(trace.as_uri() + "?mode=ro", uri=True) as db:
    db.row_factory = sqlite3.Row
    summary = {
        "activity": {kind: dict(db.execute(
            f"SELECT count(*) AS calls, sum(end-start) AS ns FROM {table}").fetchone())
            for kind, table in tables.items()},
        "device_union_ns": intervals(db, tables),
        "kernel_union_ns": intervals(db, ("kernels",)),
        "api": [dict(row) for row in db.execute("""
            SELECT s.value AS name, count(*) AS calls, sum(r.end-r.start) AS ns
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            GROUP BY r.nameId ORDER BY ns DESC
        """)],
        "kernels": [dict(row) for row in db.execute("""
            SELECT s.value AS name, count(*) AS calls, sum(k.end-k.start) AS ns
            FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.shortName
            GROUP BY k.shortName ORDER BY ns DESC
        """)],
        "copies": [dict(row) for row in db.execute("""
            SELECT e.label AS direction, count(*) AS calls, sum(c.bytes) AS bytes,
                   sum(c.end-c.start) AS ns
            FROM CUPTI_ACTIVITY_KIND_MEMCPY c JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=c.copyKind
            GROUP BY c.copyKind ORDER BY ns DESC
        """)],
        "copy_api": [dict(row) for row in db.execute("""
            SELECT e.label AS direction, count(*) AS calls, sum(r.end-r.start) AS ns
            FROM CUPTI_ACTIVITY_KIND_MEMCPY c
            JOIN CUPTI_ACTIVITY_KIND_RUNTIME r USING(correlationId)
            JOIN StringIds s ON s.id=r.nameId
            JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=c.copyKind
            WHERE s.value LIKE 'cudaMemcpyAsync%'
            GROUP BY c.copyKind ORDER BY ns DESC
        """)],
        "common_copy_sizes": [dict(row) for row in db.execute("""
            SELECT e.label AS direction, c.bytes, count(*) AS calls, sum(c.end-c.start) AS ns
            FROM CUPTI_ACTIVITY_KIND_MEMCPY c JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=c.copyKind
            GROUP BY c.copyKind, c.bytes ORDER BY calls DESC LIMIT 20
        """)],
    }
    if "--waits" in sys.argv[2:]:
        waits = """
            WITH ordered_api AS (
                SELECT s.value AS name, end-start AS ns,
                       lag(s.value) OVER thread_order AS previous_name,
                       lag(correlationId) OVER thread_order AS previous_id
                FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
                WINDOW thread_order AS (PARTITION BY globalTid ORDER BY start, end)
            )
        """
        summary["sync_by_previous_api"] = [dict(row) for row in db.execute(waits + """
            SELECT previous_name AS name, count(*) AS calls, sum(ns) AS ns
            FROM ordered_api WHERE name LIKE 'cudaStreamSynchronize%'
            GROUP BY previous_name ORDER BY ns DESC
        """)]
        summary["sync_by_previous_kernel"] = [dict(row) for row in db.execute(waits + """
            SELECT s.value AS name, count(*) AS calls, sum(a.ns) AS ns
            FROM ordered_api a
            JOIN CUPTI_ACTIVITY_KIND_KERNEL k ON k.correlationId=a.previous_id
            JOIN StringIds s ON s.id=k.shortName
            WHERE a.name LIKE 'cudaStreamSynchronize%'
            GROUP BY k.shortName ORDER BY ns DESC
        """)]
print(json.dumps(summary, indent=2))

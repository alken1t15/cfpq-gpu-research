"""Attribute GPU kernel overlap in previously unmarked SpGEMM host waits."""
from collections import defaultdict
import json
from pathlib import Path
import sqlite3
import sys


def analyze(database):
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
        sync_streams = db.execute("""
            SELECT DISTINCT deviceId, contextId, streamId
            FROM CUPTI_ACTIVITY_KIND_SYNCHRONIZATION
            WHERE streamId != 4294967295
        """).fetchall()
        if len(sync_streams) != 1:
            raise ValueError(f"Expected a single synchronized stream, got {sync_streams}")
        ranges = """
            SELECT e.globalTid, e.start, e.end
            FROM NVTX_EVENTS e LEFT JOIN StringIds s ON s.id=e.textId
            WHERE e.end IS NOT NULL AND e.endGlobalTid IS NULL
            AND coalesce(e.text, s.value) LIKE 'mxm.%'
            AND (coalesce(e.text, s.value) = 'mxm.total') = ?
            ORDER BY e.globalTid, e.start
        """
        sites, scopes = [iter(db.execute(ranges, (outer,))) for outer in (0, 1)]
        site, scope = next(sites, None), next(scopes, None)
        waits = db.execute("""
            SELECT r.globalTid, r.start, r.end
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            WHERE s.value LIKE 'cudaStreamSynchronize%'
            ORDER BY r.start
        """)
        kernels = iter(db.execute("""
            SELECT k.start, k.end, short.value, demangled.value
            FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds short ON short.id=k.shortName
            JOIN StringIds demangled ON demangled.id=k.demangledName
            WHERE k.deviceId=? AND k.contextId=? AND k.streamId=?
            ORDER BY k.start
        """, sync_streams[0]))
        kernel = next(kernels, None)
        total_ns, calls = 0, 0
        overlap = defaultdict(lambda: {"ns": 0, "calls": 0})
        host_thread = None
        for thread, start, end in waits:
            while scope and (scope[0] < thread or (scope[0] == thread and scope[2] <= start)):
                scope = next(scopes, None)
            if not (scope and scope[0] == thread and scope[1] <= start and end <= scope[2]):
                continue
            if host_thread is not None and thread != host_thread:
                raise ValueError("Expected SpGEMM calls on a single host thread")
            host_thread = thread
            while site and (site[0] < thread or (site[0] == thread and site[2] <= start)):
                site = next(sites, None)
            if site and site[0] == thread and site[1] <= start and end <= site[2]:
                continue

            total_ns += end - start
            calls += 1
            while kernel and kernel[1] <= start:
                kernel = next(kernels, None)
            seen = set()
            while kernel and kernel[0] < end:
                begin, finish, short, full = kernel
                label = short
                if short == "kernel_call_impl" and "count_nz_functor_t" in full:
                    if "lambda() (instance 1)" in full:
                        label = "count_nz candidate estimate"
                    elif "lambda() (instance 2)" in full:
                        label = "count_nz bin offsets"
                if short == "_kernel_agent":
                    if "count_nz_functor_t" in full and "::for_each_f" in full:
                        label = "count_nz row permutation"
                    elif "unique_merge_functor_t" in full and "::for_each_f" in full:
                        label = "accumulation row binning"
                    elif "__uninitialized_fill" in full:
                        label = "Thrust vector initialization"
                    elif "for_each_f" in full:
                        label = "other Thrust for_each"
                overlap[label]["ns"] += min(end, finish) - max(start, begin)
                seen.add(label)
                if finish > end:
                    break
                kernel = next(kernels, None)
            for label in seen:
                overlap[label]["calls"] += 1

    report = [{"kernel": label, **row}
              for label, row in sorted(overlap.items(), key=lambda item: -item[1]["ns"])]
    remaining_ns = total_ns - sum(row["ns"] for row in report)
    if not calls or remaining_ns < 0:
        raise ValueError("Unexpected SpGEMM wait or kernel overlap")
    return {"wait_calls": calls, "wait_ns": total_ns, "kernel_overlap_ns": total_ns - remaining_ns,
            "without_kernel_overlap_ns": remaining_ns, "kernels": report}


if __name__ == "__main__":
    database = Path(sys.argv[1]).resolve()
    print(json.dumps(analyze(database), indent=2))

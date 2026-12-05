"""Count accumulated empty products in an NVTX trace of the original SpGEMM."""
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
import sqlite3
import sys


def analyze(database):
    ranges_sql = """
        SELECT e.start, e.end, e.globalTid
        FROM NVTX_EVENTS e LEFT JOIN StringIds s ON s.id=e.textId
        WHERE coalesce(e.text, s.value)=? AND e.end IS NOT NULL AND e.endGlobalTid IS NULL
        ORDER BY e.start
    """
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
        scopes = list(db.execute(ranges_sql, ("mxm.total",)))
        starts = [start for start, _, _ in scopes]
        if len({thread for _, _, thread in scopes}) != 1 or any(
                end > next_start for (_, end, _), next_start in zip(scopes, starts[1:])):
            raise ValueError("Expected serial SpGEMM scopes")

        def scope_of(start, end, thread):
            index = bisect_right(starts, start) - 1
            if index >= 0 and end <= scopes[index][1] and thread == scopes[index][2]:
                return index
            return None

        nonempty = {scope_of(*event) for event in db.execute(ranges_sql, ("mxm.fill.output_buffer",))}
        if not nonempty or None in nonempty:
            raise ValueError("Unmatched allocation range")

        def empty_phase_ns(label):
            return sum(end - start for start, end, thread in db.execute(ranges_sql, (label,))
                       if (scope := scope_of(start, end, thread)) is not None and scope not in nonempty)

        kernels = dict(db.execute("""
            SELECT k.correlationId,sum(k.end-k.start)
            FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds d ON d.id=k.demangledName
            JOIN StringIds s ON s.id=k.shortName
            WHERE (d.value LIKE '%unique_merge_functor_t%' AND d.value LIKE '%::for_each_f%')
               OR s.value IN ('merge_path_count','merge_path_fill')
            GROUP BY k.correlationId
        """))
        merge = defaultdict(int)
        for start, end, thread, correlation in db.execute("""
            SELECT r.start,r.end,r.globalTid,r.correlationId FROM CUPTI_ACTIVITY_KIND_RUNTIME r
            JOIN StringIds s ON s.id=r.nameId WHERE s.value LIKE 'cudaLaunchKernel%'
        """):
            if correlation in kernels:
                scope = scope_of(start, end, thread)
                if scope is not None:
                    merge[scope] += kernels[correlation]
        if not merge:
            raise ValueError("No merge launches matched an SpGEMM scope")
        empty_with_merge = merge.keys() - nonempty
        return {"mxm_calls": len(scopes), "empty_products": len(scopes) - len(nonempty),
                "mxm_with_merge": len(merge), "empty_products_with_merge": len(empty_with_merge),
                "empty_scan_host_ns": empty_phase_ns("mxm.count.csr_scan"),
                "empty_read_host_ns": empty_phase_ns("mxm.fill.read_size"),
                "empty_merge_kernel_ns": sum(merge[scope] for scope in empty_with_merge),
                "all_mxm_merge_kernel_ns": sum(merge.values())}


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1]).resolve()), indent=2))

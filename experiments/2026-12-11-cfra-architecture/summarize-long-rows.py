"""Extract long-row kernel launches from the separate Nsight Systems profiles."""
import argparse
import json
from pathlib import Path
import sqlite3

QUERY = """
SELECT k.gridX, k.blockX, k.dynamicSharedMemory, k.registersPerThread, k.end-k.start
FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
WHERE instr(s.value,'count_nz_block_row_large') > 0
ORDER BY k.start
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    for row in map(json.loads, (args.profile / "results.jsonl").read_text().splitlines()):
        details = {}
        for variant in ("baseline", "candidate"):
            path = args.profile / row["graph"] / variant / "cuda.sqlite"
            with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                launches = [dict(blocks=b, threads=t, dynamic_shared_bytes=m, registers=r, ns=d)
                            for b, t, m, r, d in db.execute(QUERY)]
            details[variant] = dict(launches=launches, total_ns=sum(k["ns"] for k in launches))
        print(json.dumps(dict(graph=row["graph"], variants=details)))


if __name__ == "__main__":
    main()

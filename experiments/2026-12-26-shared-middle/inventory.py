"""Count the CSR payload for indexed operands of the pinned Java CNF."""
from collections import Counter
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import flpq_bench as b
import flpq_runtime as rt

fields = ["graph", "vertices", "labels", "entries", "active_rows", "row_table_bytes", "column_bytes",
          "load_store_matches", "candidate_pairs", "too_large_for_probe", "graph_sha256", "grammar_sha256"]
writer = csv.writer(Path(sys.argv[1]).open("x", encoding="utf-8", newline=""), lineterminator="\n")
writer.writerow(fields)
for case in rt.select([]):
    if case["grammar"] != "java_points_to.cnf":
        continue
    task, = b.plan([case], "gpu", "rewritten", "match")
    with TemporaryDirectory(dir=rt.CACHE) as temp:
        config = b.inputs(case, [task], rt.CFG, Path(temp))["rewritten"]
        graph, grammar, _ = config.read_text().strip().split(",")
        operands = {s for line in Path(grammar).read_text().splitlines() if len(line.split()) == 3
                    for s in line.split()[1:] if s.endswith("_i")}
        entries, rows = set(), set()
        for line in Path(graph).open():
            a, z, label, *extra = line.split()
            if label in operands:
                idx = int(extra[0]) if extra else 0
                entries.add((label, idx, int(a), int(z)))
                rows.add((label, idx, int(a)))
        counts = Counter((s, i) for s, i, _, _ in entries)
        costs = [v * counts["store_i", i] for (s, i), v in counts.items() if s == "load_i"]
        n = task["vertices"]
        writer.writerow([case["graph"], n, len(counts), len(entries), len(rows), 4*(n+1)*len(counts),
                         4*len(entries), sum(x > 0 for x in costs), sum(costs),
                         sum(x > min(n//2, 1 << 18) for x in costs), task["graph_sha256"],task["grammar_sha256"]])

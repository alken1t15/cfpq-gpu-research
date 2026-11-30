import csv
import json
from pathlib import Path
from statistics import median
import sys

out = Path(sys.argv[1])
cpu = [json.loads(line) for line in (out / "cpu/results.jsonl").read_text().splitlines()]
inputs = json.loads((out / "cpu/manifest.json").read_text())["inputs"]
with Path(__file__).with_name("cases.csv").open(newline="") as stream:
    cases = list(csv.DictReader(stream))
with (out / "summary.csv").open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(("graph", "implementation", "samples", "wall_s", "internal_s", "outside_internal_s"))
    incomplete = False
    for case in cases:
        graph, grammar = case["graph"], case["grammar"]
        folder = out / f"gpu-{graph}"
        manifest = json.loads((folder / "manifest.json").read_text())
        if manifest["inputs"] != {"graph.txt": inputs[graph]["cfra_graph"], grammar: inputs[graph]["grammar"]}:
            raise ValueError(f"Input mismatch on {graph}")
        expected = manifest["expected_pairs"]
        gpu = json.loads((folder / "results.json").read_text())
        groups = {
            "CFL_adv CPU": [r for r in cpu if r["graph"] == graph and r["phase"] == "measure"
                           and r["status"] == "pass" and r["actual_pairs"] == expected],
            "CFRA GPU without cache": [r for r in gpu if r["build"] == "baseline"
                                       and r["phase"].startswith("pair-") and r["exit_code"] == 0
                                       and r["pairs"] == expected],
            "CFRA GPU with cache": [r for r in gpu if r["build"] == "trial"
                                    and r["phase"].startswith("pair-") and r["exit_code"] == 0
                                    and r["pairs"] == expected],
        }
        for implementation, rows in groups.items():
            samples = [(r["wall_seconds"], r["analysis_seconds"]) for r in rows
                       if r["analysis_seconds"] is not None]
            if len(samples) != 5:
                incomplete = True
                writer.writerow((graph, implementation, len(samples), "", "", ""))
                continue
            writer.writerow((graph, implementation, len(samples), median(w for w, _ in samples),
                             median(a for _, a in samples), median(w-a for w, a in samples)))
raise SystemExit(int(incomplete))

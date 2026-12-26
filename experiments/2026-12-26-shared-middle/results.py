"""Audit checks, paired order and active plans. Rebuild CSV from JSON without a GPU."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, stdev
import math

HERE = Path(__file__).resolve().parent
KEYS = ("standard", "middle")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def audit(folder, run=None):
    manifest = json.loads(((run or folder) / "manifest.json").read_text())
    check(manifest["options"] == dict(standard="all", middle="all,middle") and
          manifest["runner"] == digest(HERE / "bench.py") and manifest["repeats"] == 5, "Protocol")
    if "remaining" in manifest:
        check(manifest["remaining"] == digest(HERE / "remaining.py"), "Different catalog driver")
    if "repeat_driver" in manifest:
        check(manifest["repeat_driver"] == digest(HERE / "repeat.py"), "Different repeat driver")
    tasks = manifest["tasks"]
    if run:
        items = [json.loads((run / f"task-{i:02d}.json").read_text()) for i in range(len(tasks))]
    else:
        items = [json.loads(line) for line in (folder / "results.jsonl").read_text().splitlines()]
    check(len(items) == len(tasks), "Missing task")
    table = []
    for i, (t, item) in enumerate(zip(tasks, items)):
        graph, mode = t["graph"], t["mode"]
        check(item["graph"] == graph and item["mode"] == mode and set(item["checks"]) == set(KEYS), graph)
        row = dict(graph=graph, mode=mode, pairs=t["expected"])
        active = []
        for k in KEYS:
            proof = item["checks"][k]
            if run:
                validate(proof, run / k / graph / mode / "pairs-gpu", "verification.json")
            row[k + "_check"] = proof["status"]
            peak = proof["device_peak_bytes"]
            row[k + "_mib"] = peak / 2**20 if peak else None
            if proof["status"] == "exact":
                check(proof["pairs_sha256"] == t["pairs_sha256"] and proof["exit_code"] == 0
                      and not proof["timeout"] and peak > 0 and proof["device_samples"] > 0, graph)
                active.append(k)
            else:
                check(proof["status"] == "memory_error" and proof["exit_code"] != 0, proof)
        if i % 2:
            active.reverse()
        plan = item["checks"]["middle"]
        for field in ("folded", "inputs", "probes"):
            row[field] = plan.get(field)
        times = {key: [] for key in KEYS}
        check(len(item["runs"]) == 5 * len(active), graph)
        for j, r in enumerate(item["runs"]):
            round_id, pos = divmod(j, len(active))
            k = active[::-1][pos] if round_id % 2 else active[pos]
            check((r["variant"], r["position"], r["repeat"]) == (k, pos+1, round_id+1) and
                  all(r[f] == t[f] for f in ("graph", "mode", "grammar", "grammar_sha256", "graph_sha256", "expected"))
                  and r["status"] == "ok" and not r["timeout"] and r["exit_code"] == 0
                  and r["reference_match"] and r["pairs"] == t["expected"] and r["device_samples"] is None
                  and math.isfinite(r["solver_seconds"]) and r["solver_seconds"] > 0, r)
            if k == "middle":
                check(all(r[f] == plan[f] for f in ("folded", "inputs", "probes")), graph)
            if run:
                validate(r, run / k / graph / mode / f"{round_id+1}-gpu", "record.json")
            times[k].append(r["solver_seconds"])
        for k in KEYS:
            row[k + "_s"] = mean(times[k]) if times[k] else None
            row[k + "_sd_s"] = stdev(times[k]) if times[k] else None
        delta = [y-x for x, y in zip(times["standard"], times["middle"])]
        row.update(change_pct=100 * mean(delta) / row["standard_s"] if delta else None,
                   wins=sum(d < 0 for d in delta) if delta else None,
                   delta_sd_s=stdev(delta) if delta else None)
        table.append(row)
        print(graph, row["folded"], row["inputs"], row["standard_s"], row["middle_s"], row["change_pct"])
    folder.mkdir(exist_ok=True, parents=True)
    if run:
        (folder / "manifest.json").write_bytes((run / "manifest.json").read_bytes())
        with (folder / "results.jsonl").open("w") as f:
            for item in items:
                f.write(json.dumps(item) + "\n")
    with (folder / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    print(sum(len(item["runs"]) for item in items), "measurements,",
          sum(v["status"] == "exact" for t in items for v in t["checks"].values()), "exact exports")
    comparable = [r for r in table if r["change_pct"] is not None]
    if comparable:
        a, b = [sum(r[key + "_s"] for r in comparable) for key in KEYS]
        print(len(comparable), "paired tasks:", a, b, 100*(b/a-1))
    print("Sum of all successful middle means:", sum(r["middle_s"] or 0 for r in table))


def validate(row, folder, name):
    saved = json.loads((folder / name).read_text())
    check(all(row[k] == v for k, v in saved.items()), folder)
    for stream in ("stdout", "stderr"):
        check(digest(folder / stream) == row[stream + "_sha256"], folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", choices=["java", "controls", "remaining", "repeat"])
    parser.add_argument("--collect", type=Path)
    args = parser.parse_args()
    audit(HERE / args.series, args.collect)

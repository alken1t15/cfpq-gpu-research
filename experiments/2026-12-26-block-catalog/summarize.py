"""Audit paired GPU trials and reproduce the per-input table without CUDA."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
KEYS = ("standard", "block")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(t, item, i, run=None):
    tag = (t["graph"], t["mode"])
    require((item["graph"], item["mode"]) == tag and set(item["checks"]) == set(KEYS), tag)
    row = {k: t[k] for k in ("category", "graph", "mode", "vertices", "expected")}
    passed = True
    for key in KEYS:
        check = item["checks"][key]
        row[key + "_check"] = check["status"]
        if check["status"] == "exact":
            require(check["exit_code"] == 0 and not check["timeout"] and check["device_samples"] > 0
                    and check["device_peak_bytes"] > 0 and check["pairs_sha256"] == t["pairs_sha256"], tag)
        else:
            passed = False
        peak = check["device_peak_bytes"]
        row[key + "_device_mib"] = round(peak / 2**20, 1) if peak else None
        if run:
            folder = run / key / tag[0] / tag[1] / "pairs-gpu"
            require(all(check[k] == v for k, v in read(folder / "verification.json").items()), tag)
            for stream in ("stdout", "stderr"):
                require(digest(folder / stream) == check[stream + "_sha256"], tag)
    runs = item["runs"]
    require((passed and len(runs) in range(2, 11, 2)) or (not passed and not runs), tag)
    values = {k: [] for k in KEYS}
    counts = set()
    for j, r in enumerate(runs):
        key = KEYS[(i + j // 2 + j % 2) % 2]
        require((r["repeat"], r["position"], r["variant"]) == (j // 2 + 1, j % 2 + 1, key)
                and all(r[k] == t[k] for k in ("graph", "mode", "grammar", "graph_sha256",
                                               "grammar_sha256", "expected"))
                and r["device_samples"] is None and r["backend"] == "gpu", tag)
        if run:
            folder = run / key / tag[0] / tag[1] / f"{r['repeat']}-gpu"
            require(all(r[k] == v for k, v in read(folder / "record.json").items()), tag)
            for stream in ("stdout", "stderr"):
                require(digest(folder / stream) == r[stream + "_sha256"], tag)
        if r["status"] != "ok":
            require(j >= len(runs) - 2, tag)
            passed = False
            continue
        require(r["pairs"] == t["expected"] and r["reference_match"] and r["exit_code"] == 0
                and not r["timeout"] and math.isfinite(r["solver_seconds"]) and r["solver_seconds"] > 0, tag)
        values[key].append(r["solver_seconds"])
        a, b, groups, products = r["counters"]
        require(a == b == 0 and 0 <= 2 * groups <= products <= 16 * groups, tag)
        if key == "standard":
            require(groups == 0, tag)
        else:
            counts.add((groups, products))
    row["status"] = "ok" if passed else "failed"
    if passed:
        require(len(runs) == 10 and len(counts) == 1, tag)
        row["groups"], row["products"] = counts.pop()
        for key, times in values.items():
            row[key + "_s"] = mean(times)
            row[key + "_sd_s"] = stdev(times)
        delta = [y - x for x, y in zip(values["standard"], values["block"])]
        row.update(delta_s=mean(delta), sd_delta_s=stdev(delta),
                   change_pct=100 * mean(delta) / row["standard_s"], wins=sum(x < 0 for x in delta))
    else:
        row.update(groups=None, products=None, standard_s=None, standard_sd_s=None,
                   block_s=None, block_sd_s=None, delta_s=None, sd_delta_s=None, change_pct=None, wins=None)
    return row


def totals(rows):
    for mode in ("original", "rewritten", "both"):
        subset = [r for r in rows if mode in (r["mode"], "both") and r["status"] == "ok"]
        for active in (None, True, False):
            group = [r for r in subset if active is None or bool(r["groups"]) == active]
            if not group:
                continue
            base, trial = [sum(r[k + "_s"] for r in group) for k in KEYS]
            print(f"{mode:10} active={str(active):5} n={len(group):2} {base:.5f} -> {trial:.5f} s "
                  f"{(trial/base-1)*100:+.2f}%  faster={sum(r['wins'] >= 3 for r in group)} by majority")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--dir", type=Path, default=HERE / "data")
    parser.add_argument("--partial", action="store_true", help="Inspect running trials without saving")
    args = parser.parse_args()
    run = args.collect
    src = run or args.dir
    manifest = read(src / "manifest.json")
    require(manifest["options"] == {"standard": "all", "block": "all,block"}
            and manifest["repeats"] == 5 and manifest["runner"] == digest(HERE / "run.py"),
            "Unexpected protocol")
    tasks = manifest["tasks"]
    require(len({(t["graph"], t["mode"]) for t in tasks}) == len(tasks), "Repeated input")
    if run:
        items = [read(run / f"task-{i:02d}.json") for i in range(len(tasks))
                 if not args.partial or (run / f"task-{i:02d}.json").exists()]
    else:
        items = [json.loads(line) for line in (src / "results.jsonl").read_text().splitlines()]
    require(len(items) == len(tasks) or args.partial, "Incomplete catalog")
    rows = [audit(tasks[i], item, i, run) for i, item in enumerate(items)]
    print(len(rows), "tasks,", sum(len(it["runs"]) for it in items), "measurements,",
          sum(c["status"] == "exact" for it in items for c in it["checks"].values()), "exact exports")
    for row in rows:
        if row["status"] != "ok":
            print("FAILED", row["graph"], row["mode"], row["standard_check"], row["block_check"])
        elif row["groups"]:
            print(row["graph"], row["mode"], row["groups"], row["products"],
                  f'{row["change_pct"]:+.2f}%', row["wins"])
    totals(rows)
    if not args.partial:
        args.dir.mkdir(exist_ok=True, parents=True)
        if run:
            (args.dir / "manifest.json").write_bytes((run / "manifest.json").read_bytes())
            with (args.dir / "results.jsonl").open("w") as f:
                for it in items:
                    f.write(json.dumps(it) + "\n")
        with (args.dir / "summary.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()

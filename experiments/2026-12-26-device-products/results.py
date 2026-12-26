"""Audit paired CPU-independent GPU measurements and summarize each graph."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev
import shutil

ROOT = Path(__file__).resolve().parent


def require(cond, detail):
    if not cond:
        raise ValueError(detail)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def collect(run, dest):
    manifest = read(run / "manifest.json")
    proofs = {}
    for task in manifest["tasks"]:
        graph, mode = task["graph"], task["mode"]
        for key in manifest["options"]:
            path = run / graph / (mode + "-" + key) / "pairs-gpu/verification.json"
            proofs[f"{graph}/{mode}/{key}"] = read(path)
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("manifest.json", "results.jsonl", "summary.csv"):
        shutil.copyfile(run / name, dest / name)
    (dest / "checks.json").write_text(json.dumps(proofs, indent=2) + "\n")


def audit(dest, write_pairs):
    manifest = read(dest / "manifest.json")
    checks = read(dest / "checks.json")
    variants = manifest["options"]
    sha = manifest["sha256"]
    repeat = dest.name == "repeat"
    if repeat:
        final = read(ROOT / "csr/manifest.json")["sha256"]["standard"]
        require(sha["gpu"] == final, "Different repeat binaries")
    else:
        require(sha["old_standard"]["cfg_bench"] == sha["standard"]["cfg_bench"], sha)
    records = [json.loads(line) for line in (dest / "results.jsonl").read_text().splitlines()]
    require(len(records) == len(manifest["tasks"]) * len(variants) * 5, "incomplete timings")
    with (dest / "summary.csv").open(newline="") as src:
        summary = {(r["graph"], r["mode"], r["variant"]): r for r in csv.DictReader(src)}
    totals = {name: 0. for name in variants}
    pairs = []
    for task in manifest["tasks"]:
        graph, mode = task["graph"], task["mode"]
        print(graph, mode)
        runs = {}
        for key in variants:
            tag = f"{graph}/{mode}/{key}"
            proof = checks[tag]
            require(proof["status"] == "exact" and proof["pairs_sha256"] == task["pairs_sha256"], tag)
            samples = [r for r in records if (r["graph"], r["mode"], r["variant"]) == (graph, mode, key)]
            require([r["repeat"] for r in samples] == list(range(1, 6)), tag)
            require(all(r["status"] == "ok" and r["pairs"] == task["expected"] for r in samples), tag)
            seconds = [r["solver_seconds"] for r in samples]
            runs[key] = seconds
            saved = summary[graph, mode, key]
            require([float(saved["s"+str(i)]) for i in range(1, 6)] == seconds, tag)
            require(mean(seconds) == float(saved["mean_s"]) and stdev(seconds) == float(saved["sd_s"]), tag)
            totals[key] += 1000 * mean(seconds)
            print(f"  {key:14s} {1000*mean(seconds):8.3f} ms  sd {1000*stdev(seconds):7.3f}",
                  sorted({str(r["counters"]) for r in samples}))
        for key in variants:
            if key.startswith("old_") or (repeat and key == "standard"):
                continue
            old, new = runs["standard" if repeat else "old_" + key], runs[key]
            delta = [1000*(b-a) for a, b in zip(old, new)]
            pairs.append([graph, mode, key, 1000*mean(old), 1000*mean(new),
                          100*(mean(new)/mean(old)-1), 100*(mean(new)/mean(runs["standard"])-1),
                          sum(d < 0 for d in delta), mean(delta), stdev(delta)])
    if write_pairs:
        with (dest / "paired.csv").open("w", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(["graph", "mode", "option", "old_ms", "new_ms", "change_pct",
                             "vs_new_standard_pct", "wins_of_5", "mean_delta_ms", "sd_delta_ms"])
            writer.writerows(pairs)
    print(len(checks), "exact exports,", len(records), "timings")
    for key in variants:
        if key.startswith("old_") or (repeat and key == "standard"):
            continue
        old, new = totals["standard" if repeat else "old_" + key], totals[key]
        print(f"{key:10s} {old:8.3f} -> {new:8.3f} ms  {(new/old-1)*100:+.2f}%  "
              f"vs new standard {(new/totals['standard']-1)*100:+.2f}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", choices=("ell", "csr", "repeat", "inputs"))
    parser.add_argument("--collect", type=Path)
    args = parser.parse_args()
    folder = ROOT / args.series
    if args.series == "inputs":
        if args.collect:
            folder.mkdir(parents=True, exist_ok=True)
            for name in ("manifest.json", "checks.jsonl"):
                shutil.copyfile(args.collect / name, folder / name)
        manifest = read(folder / "manifest.json")
        require(manifest["sha256"]["gpu"] == read(ROOT / "csr/manifest.json")["sha256"]["standard"],
                "Different input-check binaries")
        records = [json.loads(line) for line in (folder / "checks.jsonl").read_text().splitlines()]
        require(len(records) == len(manifest["tasks"]), "Incomplete input checks")
        for task, row in zip(manifest["tasks"], records):
            require(all(row[k] == task[k] for k in ("graph", "mode", "pairs_sha256"))
                    and row["status"] == "exact", row)
            print(task["graph"], task["mode"], task["vertices"], task["expected"], row["stats"])
    else:
        if args.collect:
            collect(args.collect, folder)
        audit(folder, bool(args.collect))

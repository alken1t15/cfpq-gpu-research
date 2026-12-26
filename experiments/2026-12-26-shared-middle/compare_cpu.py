"""Audit the separate FastMatrix comparison and its exact exports."""
import argparse
import csv
import json
from pathlib import Path
import shutil
from statistics import mean, stdev
from results import HERE, check, digest, validate

SIDES = ("cpu", "gpu")


def read(p):
    return json.loads(p.read_text())


def main(run):
    folder = HERE / "comparison"
    src = run or folder
    for name, value in read(src / "completed.json").items():
        check(digest(src / name) == value, name)
    meta = read(src / "manifest.json")
    gpu = read(HERE / "java/manifest.json")
    check(meta["sha256"]["gpu"] == gpu["sha256"] and meta["hardware"] == gpu["hardware"], "GPU changed")
    check(meta["commands"] == {"cpu": ["-t", "-a", "CFL_adv", "-efbl"],
                                "gpu": ["-t", "-a", "CFRA_gpu", "--gpu-options", "all,middle"]}, "flags")
    check(meta["repeats"] == 5 and meta["threads"] == 4 and len(meta["tasks"]) == 8, "run parameters")
    checks = {} if run else read(folder / "checks.json")
    raw = [json.loads(line) for line in (src / "results.jsonl").read_text().splitlines()]
    with (src / "summary.csv").open(newline="") as f:
        summary = {r["graph"]: r for r in csv.DictReader(f)}
    check(len(raw) == 80 and len(summary) == 8, "incomplete comparison")
    totals = [0., 0.]
    for i, t in enumerate(meta["tasks"]):
        g = t["graph"]
        check(dict(t, backends=["gpu"]) in gpu["tasks"], g)
        for j, side in enumerate(SIDES):
            key = g + "/" + side
            if run:
                base = run / g / t["mode"]
                path = base / ("pairs-" + side)
                checks[key] = read(path / "verification.json")
                validate(checks[key], path, "verification.json")
            proof = checks[key]
            check(proof["status"] == "exact" and proof["pairs_sha256"] == t["pairs_sha256"], key)
            runs = [r for r in raw if r["graph"] == g and r["backend"] == side]
            check(len(runs) == 5, key)
            for k, r in enumerate(runs):
                check(r["repeat"] == k + 1 and r["position"] == 1 + ((i + j + k) % 2)
                      and r["status"] == "ok" and r["pairs"] == t["expected"] and
                      all(r[f] == t[f] for f in ("grammar_sha256", "graph_sha256", "mode", "expected")), key)
                if run:
                    validate(r, base / f"{k+1}-{side}", "record.json")
            times = [r["solver_seconds"] for r in runs]
            for metric, value in (("mean_s", mean(times)), ("stdev_s", stdev(times))):
                check(abs(value - float(summary[g][side + "_" + metric])) < 1e-9, key)
            totals[j] += mean(times)
    check(len(checks) == 16, "missing proof")
    if run:
        folder.mkdir(exist_ok=True)
        for name in ("completed.json", "manifest.json", "results.jsonl", "summary.csv"):
            shutil.copyfile(run / name, folder / name)
        (folder / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    print("80 correct counts and 16 exact exports. CPU / GPU sums:", *totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    main(parser.parse_args().collect)

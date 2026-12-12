"""Compare harness wall time with GNU time for the very same CFRA processes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
PASSES = ("paired", "control", "confirm")
SIDES = ("baseline", "candidate")


def read_raw(folder, run):
    contents = (folder / "time.txt").read_bytes()
    text = contents.decode()
    match = re.search(r"Elapsed .*?\): (\d+):(\d+\.\d+)\s*$", text, re.M)
    if not match or "Exit status: 0" not in text:
        raise ValueError(folder)
    seconds = int(match[1]) * 60 + float(match[2])
    stdout = (folder / "stdout").read_text()
    if float(re.search(r"^AnalysisTime: (\S+)", stdout, re.M)[1]) != run["analysis_seconds"]:
        raise ValueError(folder)
    if int(re.search(r"^#SEdges: (\d+)", stdout, re.M)[1]) != run["pairs"]:
        raise ValueError(folder)
    return dict(seconds=seconds, sha256=hashlib.sha256(contents).hexdigest())


def audit(root, published):
    records = []
    for stage in PASSES:
        path = HERE / f"row-scan-{stage}.jsonl"
        directory = "confirm-fresh" if stage == "confirm" else stage
        for line in path.read_text().splitlines():
            row = json.loads(line)
            graph, pair = row["graph"], row["pair"]
            record = dict(stage=stage, graph=graph, pair=pair)
            for k in SIDES:
                run = row["variants"][k]
                if root:
                    record[k] = read_raw(root / directory / graph / f"{pair}-{k}", run)
                else:
                    entry = published[len(records)]
                    if (entry["stage"], entry["graph"], entry["pair"]) != (stage, graph, pair):
                        raise ValueError(entry)
                    record[k] = entry[k].copy()
                record[k]["overhead"] = run["wall_seconds"] - record[k]["seconds"]
            records.append(record)
    if len(records) != 102:
        raise ValueError("Incomplete passes")
    return records


def report(rows, name):
    graphs = list(dict.fromkeys(r["graph"] for r in rows))
    totals = [0, 0]
    for g in graphs:
        times = [median(r[k]["seconds"] for r in rows if r["graph"] == g) for k in SIDES]
        if g != "gson":
            totals = [x + y for x, y in zip(totals, times)]
        if name == "combined":
            print(f"| {g} | {times[0]:.3f} | {times[1]:.3f} | {times[1]/times[0]-1:+.2%} |")
    print(f"| {name} | {totals[0]:.3f} | {totals[1]:.3f} | {totals[1]/totals[0]-1:+.2%} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path, help="Local run directory with time.txt and stdout")
    args = parser.parse_args()
    saved = HERE / "row-scan-elapsed.jsonl"
    published = [] if args.extract else [json.loads(line) for line in saved.read_text().splitlines()]
    rows = audit(args.extract, published)
    if args.extract:
        for record in rows:
            print(json.dumps(record))
        return
    if published != rows:
        raise ValueError("Inconsistent elapsed time or overhead")
    for stage in PASSES:
        report([r for r in rows if r["stage"] == stage], stage)
    report(rows, "combined")
    main_rows = [r for r in rows if r["graph"] != "gson"]
    print("wins", sum(r["candidate"]["seconds"] < r["baseline"]["seconds"] for r in main_rows))
    for k in SIDES:
        extra = [r[k]["overhead"] for r in main_rows]
        print(k, min(extra), median(extra), max(extra))


if __name__ == "__main__":
    main()

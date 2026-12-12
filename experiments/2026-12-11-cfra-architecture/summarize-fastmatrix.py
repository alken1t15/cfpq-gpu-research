"""Summarize complete fresh-process pairs and verify counts, order and exact checks."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def require(condition, label):
    if not condition:
        raise ValueError(label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path, help="Common prefix of archived data files")
    args = parser.parse_args()
    base = args.prefix
    manifest = json.loads(Path(f"{base}-builds.json").read_text())
    path = Path(f"{base}-paired.jsonl")
    rows = load(path)
    exact = load(Path(f"{base}-exact.jsonl"))
    probes = {r["graph"]: r for r in exact}
    check = json.loads(Path(f"{base}-exact-builds.json").read_text())
    require(hashlib.sha256(path.read_bytes()).hexdigest() == check["timings_sha256"], "timings SHA")
    graphs = manifest["graphs"]
    require(len(set(graphs)) == len(graphs) == len(exact)
            and set(probes) == {r["graph"] for r in rows} == set(graphs), "graph set")
    reference = {r["graph"]: r for r in load(Path(__file__).with_name("recursive-factor-paired.jsonl"))}
    n = manifest["repeats"]
    totals = [0.0, 0.0]
    wins = completed = 0
    print("| Граф | Пар ответа | CPU, с | GPU, с | CPU/GPU | Медиана отношений по парам | Координаты CPU |")
    print("|---|---:|---:|---:|---:|---:|---|")
    for idx, graph in enumerate(graphs):
        group = [r for r in rows if r["graph"] == graph]
        ref, probe = reference[graph], probes[graph]
        count = ref["variants"]["candidate"]["pairs"]
        require(probe["pairs"] == count and probe["grammar"] == ref["grammar"], graph)
        require(0 < len(group) <= n + 1, graph)
        failed = None
        for i, row in enumerate(group):
            order = ["gpu", "cpu"] if (idx + i) % 2 else ["cpu", "gpu"]
            require(row["pair"] == i and row["order"] == order and set(row["variants"]) == set(order)
                    and row["phase"] == ("measure" if i else "warmup"), graph)
            require(row["expected"] == count and row["grammar"] == ref["grammar"]
                    and row["hashes"] == group[0]["hashes"]
                    and row["hashes"]["cfra_graph"] == ref["inputs"]["graph.txt"]
                    and row["hashes"]["grammar"] == ref["inputs"][ref["grammar"]], graph)
            for name, result in row["variants"].items():
                ok = result["exit_code"] == 0 and result["counts"] == [str(count)]
                require(ok == result["ok"] and result["wall_seconds"] > 0, graph)
                if not ok:
                    require(i == len(group) - 1 and failed is None, graph)
                    failed = name
        if failed:
            print(f"| {graph} | {count} | — | — | — | — | {failed.upper()} не прошёл проверку |")
            continue
        require(len(group) == n + 1, f"{graph}: incomplete pairs")
        values = [r["variants"] for r in group[1:]]
        cpu, gpu = (median(r[k]["wall_seconds"] for r in values) for k in ("cpu", "gpu"))
        paired = median(r["cpu"]["wall_seconds"] / r["gpu"]["wall_seconds"] for r in values)
        status = "совпали" if probe["status"] == "exact" else probe["status"]
        print(f"| {graph} | {count} | {cpu:.3f} | {gpu:.3f} | {cpu / gpu:.3f} | {paired:.3f} | {status} |")
        if graph != "gson" and probe["status"] == "exact":
            totals[0] += cpu
            totals[1] += gpu
            completed += 1
            wins += gpu < cpu
    if completed:
        cpu, gpu = totals
        print(f"| Сумма ({completed}, без gson) | | {cpu:.3f} | {gpu:.3f} | {cpu / gpu:.3f} | | GPU быстрее на {wins} |")


if __name__ == "__main__":
    main()

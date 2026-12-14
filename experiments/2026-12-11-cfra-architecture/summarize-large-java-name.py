"""Verify the stored large-graph journals without the archives or CUDA."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def display(record):
    if record["completed"]:
        return f'{record["wall_seconds"]:.3f}'
    if record["timeout"]:
        return "timeout"
    if "cuBool error 4 " in record["error"]:
        return "cuBool 4"
    if "-102" in record["error"]:
        return "GraphBLAS -102"
    return f'error {record["exit_code"]}'


def check_output(journal, base, record):
    for channel in ("stdout", "stderr"):
        path = f"{base}/{channel}"
        digest = hashlib.sha256(journal.pop(path).encode("utf-8")).hexdigest()
        require(digest == record[channel + "_sha256"], path)


def main():
    outputs = {r["file"]: r["content"] for r in read(HERE / "large-java-name-output.jsonl")}
    with (HERE / "large-java-name-catalog.csv").open() as f:
        catalog = {r["graph"]: r for r in csv.DictReader(f)}
    stock = json.loads((HERE / "fastmatrix-product-rows-builds.json").read_text())
    tools = json.loads((HERE / "fastmatrix-product-rows-exact-builds.json").read_text())
    seen = set()
    print("| Graph | Nodes | Edges | Reference | CPU first | GPU first | Retry CPU | Median CPU | Median GPU | CPU/GPU | Labels | GiB | Exact |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for path in sorted(HERE.glob("large-java-name-verify-*.jsonl")):
        check = json.loads(path.with_suffix(".json").read_text())
        for key in ("extractor", "checker"):
            require(check[key] == tools[key], key)
        exact = {r["graph"]: r for r in read(path)}
        require(list(exact) == check["graphs"], path)
        graphs = []
        for stage, digest in check["inputs"].items():
            log = HERE / f"large-java-name-{stage}.jsonl"
            require(sha(log) == digest, log)
            builds = json.loads(log.with_suffix(".json").read_text())
            for key in ("cpu", "gpu", "libraries", "cpu_source", "modes"):
                require(check[key] == builds[key] == stock[key], key)
            require(check["script_sha256"] == builds["script_sha256"] == sha(HERE / "large-java-name.py"), log)
            rows = read(log)
            require(list(dict.fromkeys(r["graph"] for r in rows)) == builds["graphs"], stage)
            for i, g in enumerate(builds["graphs"]):
                graphs.append(g)
                require(g not in seen, g)
                seen.add(g)
                ref, ex = catalog[g], exact[g]
                group = [r for r in rows if r["graph"] == g]
                first = group[0]
                count = int(ref["expected_pairs"]) if ref["expected_pairs"] else None
                for j, r in enumerate(group):
                    require(r["vertices"] == int(ref["vertices"]) and r["original_edges"] == int(ref["edges"])
                            and r["input_edges"] == 2 * r["original_edges"] + r["markers"]
                            and r["grammar"] == ref["grammar"] and r["expected"] == count, g)
                    require(r["archive_sha256"] == ref["archive_sha256"] and
                            all(r[k] == first[k] for k in ("cfra_graph", "cfg_bench_graph", "grammar_sha256")), g)
                    order = ["gpu", "cpu"] if (i + j) % 2 else ["cpu", "gpu"]
                    require(r["order"] == order and r["pair"] == j and
                            r["phase"] == ("measure" if j else "warmup"), g)
                    variants = r["variants"]
                    for side, v in variants.items():
                        check_output(outputs, f"{stage}/{g}/{j}-{side}", v)
                        require(v["wall_seconds"] > 0 and v["timeout"] == (v["exit_code"] is None), g)
                        if v["completed"]:
                            require(v["exit_code"] == 0 and (count is None or v["pairs"] == count), g)
                    same = all(variants[k]["completed"] for k in order) and variants["cpu"]["pairs"] == variants["gpu"]["pairs"]
                    require(same == r["comparable"] and (same or j == len(group) - 1), g)
                require(len(group) == 3 or not group[-1]["comparable"], g)
                require(ex["index_bytes"] == 4 and ex["input_offsets_bytes"] ==
                        ex["nonempty_labels"] * (first["vertices"] + 1) * 4, g)
                base = path.stem.removeprefix("large-java-name-") + "/" + g
                census = outputs.pop(base + "/census.txt")
                require(f'Census {ex["nonempty_labels"]} {ex["entries"]} {ex["index_bytes"]}' in census.splitlines(), g)
                a, b = [first["variants"][k] for k in ("cpu", "gpu")]
                retry = ex.get("retry")
                if retry:
                    check_output(outputs, base + "/retry", retry)
                    require(not a["completed"] and check["retry"], g)
                    require(not retry["completed"] or count is None or retry["pairs"] == count, g)
                expected_exports = {k for k, v in (("cpu", retry or a), ("gpu", b)) if v["completed"]}
                for side in expected_exports:
                    record = ex[side + "_export"]
                    check_output(outputs, base + "/" + side, record)
                    require(record["exit_code"] == 0, g)
                require(set(ex["exports"]) == expected_exports and len(set(ex["exports"].values())) <= 1, g)
                if expected_exports and count is not None:
                    require(len(ex["reference_sha256"]) == 64, g)
                stats = ["—"] * 3
                if len(group) == 3 and all(r["comparable"] for r in group):
                    cpu, gpu = [median(r["variants"][k]["wall_seconds"] for r in group[1:]) for k in ("cpu", "gpu")]
                    stats = [f"{v:.3f}" for v in (cpu, gpu, cpu / gpu)]
                data = [g, first["vertices"], first["original_edges"], count if count is not None else "—",
                        display(a), display(b), display(retry) if retry else "—", *stats,
                        ex["nonempty_labels"], f'{ex["input_offsets_bytes"]/2**30:.2f}',
                        "+".join(sorted(expected_exports)) if count is not None and expected_exports else "—"]
                print("| " + " | ".join(map(str, data)) + " |")
        require(graphs == list(exact), path)
    require(len(seen) == 7 and not outputs, "incomplete records")


if __name__ == "__main__":
    main()

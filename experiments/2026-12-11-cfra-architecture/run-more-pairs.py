"""Run the existing CPU/GPU protocol on other FLPQ graphs, then check separate exports."""
import csv
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CHECK = runpy.run_path(str(HERE / "check-large-java-name.py"))
PAIR = CHECK["PAIR"]
ROOT, DATA, sha = (PAIR[k] for k in ("ROOT", "DATA", "sha"))
QUERIES = {
    "biological_uniprot": "unigraph_2.cnf",
    "context_sensitive_data_flow": "aa.cnf",
    "field_sensitive_alias": "vf.cnf",
    "data_provenance": "prov_derivation.cnf",
    "rdf": "nested_parentheses_subClassOf_type.cnf",
    "java_points_to": "java_points_to.cnf",
}


def prepare(name, work):
    info = json.loads((DATA / "registry.json").read_text())["graphs"][name]
    grammar = QUERIES[info["category"]]
    archive = DATA / "graph" / f"{name}.tar.gz"
    if sha(archive) != info["sha256"]:
        raise ValueError(f"{name}: archive digest")
    opts, expected, hashes = PAIR["RUN"]["prepare"](name, work, grammar)
    selection, folder = work / "one.csv", work / "cfg"
    selection.write_text(f"graph,grammar\n{name},{grammar}\n")
    subprocess.run([sys.executable, ROOT / "scripts/prepare-cfg-bench.py", "--out", folder,
                    "--case-list", selection], check=True)
    case = folder / name / "case.csv"
    with case.open() as source:
        (graph, rules, count), = csv.reader(source)
    cfg = json.loads((folder / "inputs.json").read_text())[name]
    if (expected != int(count) or cfg["grammar"] != hashes[grammar] or sha(Path(rules)) != hashes[grammar]
            or cfg["cfra_graph"] != hashes["graph.txt"] or sha(Path(graph)) != cfg["cfg_bench_graph"]):
        raise ValueError(f"{name}: different input")
    highest, markers, edges = -1, 0, 0
    with Path(opts[1]).open() as edge_list:
        for line in edge_list:
            i, j, label = line.split()
            highest = max(highest, int(i), int(j))
            markers += label.startswith("__cfra_dimension")
            edges += 1
    if highest+1 != info["num_nodes"] or markers > 1 or edges != 2 * info["num_edges"] + markers:
        raise ValueError((name, highest + 1, edges, markers, info))
    inputs = dict(graph=name, category=info["category"], grammar=grammar, expected=expected,
                  vertices=highest+1, original_edges=info["num_edges"], input_edges=edges, markers=markers,
                  archive_sha256=info["sha256"], cfra_graph=cfg["cfra_graph"], cfg_bench_graph=cfg["cfg_bench_graph"],
                  grammar_sha256=cfg["grammar"])
    return inputs, case, [*opts, "--algo", "incremental"]


def main():
    mode = sys.argv.pop(1)
    if mode not in ("pair", "exact"):
        raise ValueError(mode)
    # Reuse the original order, warmup, timers, memory limits and export procedures.
    stock = json.loads((HERE / "compact-indexed-smallcpu-builds.json").read_text())
    PAIR["STOCK"].update(stock)
    PAIR["prepare"] = PAIR["main"].__globals__["prepare"] = prepare
    runner = PAIR if mode == "pair" else CHECK
    runner["main"]()


if __name__ == "__main__":
    main()

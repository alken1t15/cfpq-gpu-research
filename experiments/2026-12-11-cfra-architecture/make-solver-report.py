"""Generate the FLPQ table from the internal CPU and GPU solver times."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import mean

HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE / "make-five-runs-report.py"))
REPORT = OLD["REPORT"]
OUT = OLD["OUT"].with_name("cfpq-flpq-table-solver.pdf")


def collect():
    gpu_manifest = json.loads((HERE / "gpu-solver-five-builds.json").read_text())
    cpu_path = HERE / "cpu-solver-five.jsonl"
    if sha256(cpu_path.read_bytes()).hexdigest() != gpu_manifest["cpu_results_sha256"]:
        raise ValueError("CPU results differ from the GPU run manifest")
    runs = [defaultdict(list), defaultdict(list)]
    for book, name in zip(runs, ("cpu-solver-five", "gpu-solver-five")):
        for row in REPORT["load"](name):
            book[row["graph"]].append(row)
    original_rows = list(OLD["collect"]())
    graphs = {row[1] for row in original_rows}
    if any(book.keys() != graphs for book in runs):
        raise ValueError("Incomplete solver series")
    for label, graph, reference, _, _ in original_rows:
        cpu, gpu = (book[graph] for book in runs)
        if [r["repeat"] for r in cpu] != list(range(1, 6)) or [r["repeat"] for r in gpu] != list(range(1, 6)):
            raise ValueError(f"{graph}: expected five runs per solver")
        for a, b in zip(cpu, gpu):
            keys = ("expected", "archive_sha256", "cfra_graph", "cfg_bench_graph", "grammar_sha256")
            if (any(a[key] != b[key] for key in keys)
                    or a["cpu_grammar_sha256"] != b["solver_grammar_sha256"]):
                raise ValueError(f"{graph}: incompatible inputs")
        times = []
        for records in (cpu, gpu):
            successful = [r["solver_seconds"] for r in records if r["reference_match"]]
            times.append(REPORT["fmt"](mean(successful)) if len(successful) == 5 else "-")
        yield (label, graph, reference, *times)


def main():
    categories = list(REPORT["REPORT"]["CATEGORY"])
    rows = sorted(collect(), key=lambda row: categories.index(row[0]))
    draw = REPORT["draw"]
    draw.__globals__["OUT"] = OUT
    draw(rows, header_lines=[
        f"Восемь категорий FLPQ, {len(rows)} графов.",
        "На CPU запущен FastMatrix (CFL_adv -t -efbl), на GPU запущена CFRA incremental.",
        "В таблице среднее время пяти запусков решателя в секундах после подготовки входа.",
        "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГБ)",
    ])
    print(OUT)


if __name__ == "__main__":
    main()

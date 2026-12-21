"""Generate the interim table with fresh CPU solver times and historical GPU process times."""
import json
from pathlib import Path
import runpy
from statistics import mean

HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE / "make-five-runs-report.py"))
REPORT = OLD["REPORT"]
OUT = OLD["OUT"].with_name("cfpq-flpq-table-cpu-solver.pdf")


def main():
    manifest = json.loads((HERE / "cpu-solver-five-builds.json").read_text())
    stock = json.loads((HERE / "five-runs-builds.json").read_text())
    assert manifest["cpu"] == stock["cpu"] and manifest["cpu_source"] == stock["cpu_source"]
    runs = REPORT["load"]("cpu-solver-five")
    old = list(OLD["collect"]())
    original = REPORT["load"]("five-runs")
    inputs = {r["graph"]: r for r in original}
    assert len(runs) == 5 * len(old) == 200
    assert {r["graph"] for r in runs} == set(inputs)
    rows = []
    for label, graph, ref, _, gpu in old:
        records = [r for r in runs if r["graph"] == graph]
        assert [r["repeat"] for r in records] == list(range(1, 6))
        for r in records:
            for key in ("expected", "archive_sha256", "cfra_graph", "cfg_bench_graph", "grammar_sha256"):
                assert r[key] == inputs[graph][key], (graph, key)
            assert r["cpu_grammar_sha256"] == records[0]["cpu_grammar_sha256"]
        successful = [r["solver_seconds"] for r in records if r["reference_match"]]
        cpu = REPORT["fmt"](mean(successful)) if len(successful) == 5 else "-"
        rows.append((label, graph, ref, cpu, gpu))
    categories = list(REPORT["REPORT"]["CATEGORY"])
    rows.sort(key=lambda r: categories.index(r[0]))
    draw = REPORT["draw"]
    draw.__globals__["OUT"] = OUT
    draw(rows, header_lines=[
        "Восемь категорий FLPQ, 40 графов. CPU — FastMatrix (CFL_adv -t -efbl), 4 потока.",
        "CPU — среднее время пяти вычислений, с переписыванием применимых грамматик.",
        "GPU — прежние медианы полного запуска CFRA incremental. Границы времени различаются.",
        "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГБ)",
    ])
    print(OUT)


if __name__ == "__main__":
    main()

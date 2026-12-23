"""Reproduce the 23 December solver report from the two archived five-run series."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import runpy
from statistics import mean

HERE = Path(__file__).resolve().parent
TABLE = runpy.run_path(str(HERE / "make-more-pairs-report.py"))
ORDER = list(TABLE["REPORT"]["CATEGORY"])
OUT = TABLE["OUT"].with_name("cfpq-flpq-2026-12-23.pdf")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def collect():
    cpu_info = TABLE["manifest"]("cpu-solver-five")
    gpu_info = TABLE["manifest"]("fill-rows")["series"]
    adapter = TABLE["manifest"]("gpu-original-five")
    cfra, cubool = [line.split()[0] for line in (HERE / "fill-rows-installed.sha256").read_text().splitlines()]
    require((gpu_info["sha256"]["cfra"], gpu_info["sha256"]["new"], gpu_info["sha256"]["cfg"]) ==
            (cfra, cubool, adapter["cfg_sha256"]), "GPU build mismatch")
    require(cubool.startswith("63fc9ce8") and cfra == adapter["cfra_sha256"], "Unexpected release")
    require((cpu_info["mode"], cpu_info["timer"], cpu_info["threads"], cpu_info["repeats"]) ==
            ("CFL_adv -t -efbl", "adapter.run", 4, 5), "CPU settings")
    require((gpu_info["grammar"], gpu_info["warmup"], gpu_info["repeats"], gpu_info["omp"]) ==
            ("original", 0, 5, 4), "GPU settings")
    require(sha256((HERE / "cpu-solver-five.jsonl").read_bytes()).hexdigest() ==
            adapter["cpu_results_sha256"], "Changed CPU catalog")
    cases = HERE / "five-runs-cases.csv"
    require(sha256(cases.read_bytes()).hexdigest() == cpu_info["cases_sha256"], "Changed inputs")
    with cases.open(encoding="utf-8", newline="") as src:
        catalog = list(csv.DictReader(src))
    require([r["graph"] for r in catalog] == gpu_info["graphs"], "Graph order")
    # Use the first complete, pre-defined block for every graph. Do not mix in
    # reverse runs, targeted repeats, or the subsequent unfinished experiment.
    cpu = TABLE["load"]("cpu-solver-five")
    gpu = [r for r in TABLE["load"]("fill-rows-pairs")
           if r["series"] == "series" and r["version"] == "new"]
    exports = TABLE["load"]("fill-rows-exact")
    exact = {r["graph"]: r for r in exports}
    require(len(exact) == len(exports) == len(catalog) == 40 and len(cpu) == len(gpu) == 200,
            "Incomplete series")
    equivalents = {r["graph"]: r["reference_export_sha256"]
                   for r in TABLE["load"]("cpu-reference-audit-extra-exact") if r["exact"]}
    equivalents.update((r["graph"], r["reference_sha256"])
                       for r in TABLE["load"]("cpu-solver-five-exact-extra") if r["exact"])
    equivalents.update((r["graph"], r["hashes"]["rewritten"])
                       for r in TABLE["load"]("cpu-reference-audit-threads-exact") if r.get("equal"))

    rows = []
    changed = defaultdict(int)
    for i, case in enumerate(catalog):
        name, expected = case["graph"], int(case["expected"])
        ref = exact[name]
        require(ref["status"] == "exact" and ref["expected"] == expected
                and ref["reference_sha256"] == ref["pairs_sha256"], name)
        first = cpu[i * 5]
        category = first["category"]
        if first["cpu_grammar_sha256"] != first["grammar_sha256"]:
            require(equivalents[name] == ref["pairs_sha256"], name + " rewritten coordinates")
            changed[category] += 1
        times = []
        for series in (cpu, gpu):
            block = series[i * 5:i * 5 + 5]
            for repeat, row in enumerate(block, 1):
                require(row["graph"] == name and row["repeat"] == repeat and row["exit_code"] == 0
                        and not row["timeout"] and row["reference_match"] and row["pairs"] == expected
                        and isfinite(row["solver_seconds"]) and row["solver_seconds"] > 0, (name, repeat))
                if series is cpu:
                    require(row["grammar"] == case["grammar"] and row["expected"] == expected
                            and all(row[k] == first[k] for k in ("category", "cfg_bench_graph",
                                    "grammar_sha256", "cpu_grammar_sha256")), name)
            times.append(TABLE["fmt"](mean(r["solver_seconds"] for r in block)))
        label = "Анализ алиасов C" if category == "c_alias_analysis" else TABLE["CATEGORY"][category]
        rows.append((label, name, TABLE["integer"](expected), *times))
    require(changed == {"java_points_to": 8, "c_alias_analysis": 2}, "Grammar coverage")
    require(len({r[1] for r in rows}) == 40 and {r[0] for r in rows} == set(ORDER), "Report coverage")
    return sorted(rows, key=lambda row: ORDER.index(row[0]))


if __name__ == "__main__":
    draw = TABLE["draw"]
    draw.__globals__["OUT"] = OUT
    draw(collect(), header_lines=[
        "40 графов из восьми категорий. Указано среднее время решателя за пять запусков через CFG_bench.",
        "На CPU запущен FastMatrix (CFL_adv -efbl, 4 потока), на GPU запущена CFRA incremental с cuBool.",
        "На 30 графах грамматики совпадают. Для Java points-to и анализа алиасов C на CPU использованы",
        "переписанные грамматики, на GPU сохранены исходные грамматики FLPQ.",
        "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГБ)",
    ])
    print(OUT)

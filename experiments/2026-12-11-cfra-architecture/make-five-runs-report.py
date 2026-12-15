"""Generate the FLPQ comparison with five fresh timings per backend."""
import csv
from hashlib import sha256
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
BASE = runpy.run_path(str(HERE / "make-large-rdf-provenance-report.py"))
REPORT = BASE["REPORT"]
OUT = BASE["OUT"].with_name("cfpq-flpq-table-five-runs.pdf")
SIDES = ("cpu", "gpu")


def collect():
    manifest = REPORT["manifest"]("five-runs")
    stock = REPORT["manifest"]("compact-indexed-smallcpu")
    keys = ("cpu", "gpu", "libraries", "cpu_source", "modes")
    if any(manifest[key] != stock[key] for key in keys) or manifest["repeats"] != 5:
        raise ValueError("Unexpected benchmark configuration")
    selection = HERE / "five-runs-cases.csv"
    if sha256(selection.read_bytes()).hexdigest() != manifest["cases_sha256"]:
        raise ValueError("Case list digest differs from the benchmark")
    with selection.open(newline="") as src:
        cases = list(csv.DictReader(src))
    baseline = {r[1]: r for r in REPORT["table_rows"]() + list(BASE["new_rows"]())}
    if {r["graph"] for r in cases} != baseline.keys() - {"guava", "shattered_pixel_dungeon", "libgdx"}:
        raise ValueError("Unexpected report selection")
    measurements = REPORT["load"]("five-runs")
    graphs = [case["graph"] for case in cases]
    if manifest["graphs"] != graphs or [r["graph"] for r in measurements] != [g for g in graphs for _ in range(5)]:
        raise ValueError("Incomplete benchmark")
    for i, case in enumerate(cases):
        graph, grammar, expected = case["graph"], case["grammar"], int(case["expected"])
        if baseline[graph][2] != REPORT["integer"](expected):
            raise ValueError(f"{graph}: reference count differs from the previous report")
        runs = measurements[i * 5:(i + 1) * 5]
        for n, r in enumerate(runs, 1):
            order = SIDES[::-1] if (i + n) % 2 else SIDES
            if r["pair"] != n or tuple(r["order"]) != order or (r["grammar"], r["expected"]) != (grammar, expected):
                raise ValueError((graph, n))
            for key in ("archive_sha256", "cfra_graph", "cfg_bench_graph", "grammar_sha256"):
                if runs[0][key] != r[key]:
                    raise ValueError((graph, key))
        times = []
        for side in SIDES:
            success = []
            for r in runs:
                v = r["variants"][side]
                if v["completed"] and v["reference_match"] and v["pairs"] == expected and v["exit_code"] == 0:
                    success.append(r)
            times.append(REPORT["fmt"](REPORT["wall"](success, side)) if len(success) == 5 else "-")
        yield (*baseline[graph][:3], *times)


def main():
    categories = list(REPORT["REPORT"]["CATEGORY"])
    rows = sorted(collect(), key=lambda row: categories.index(row[0]))
    draw = REPORT["draw"]
    draw.__globals__["OUT"] = OUT
    draw(rows, header_lines=[
        f"Восемь категорий FLPQ, {len(rows)} графов.",
        "На CPU запущен FastMatrix (CFL_adv -t -efbl), на GPU — CFRA в режиме incremental с cuBool.",
        "В таблице приведены медианы пяти замеров полного времени запуска в секундах.",
        "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГБ)",
    ])
    print(OUT)


if __name__ == "__main__":
    main()

"""Compare FastMatrix and two grammar choices for CFRA on the FLPQ catalog."""
from collections import defaultdict
import json
from pathlib import Path
import runpy
from statistics import mean

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
SOLVER = runpy.run_path(str(HERE / "make-solver-report.py"))
REPORT = SOLVER["REPORT"]
OUT = SOLVER["OUT"].with_name("cfpq-flpq-grammars.pdf")
EDGES = (22, 139, 283, 357, 418, 497, A4[0] - 22)


def collect():
    base = json.loads((HERE / "gpu-solver-five-builds.json").read_text())
    original = json.loads((HERE / "gpu-original-five-builds.json").read_text())
    if original != dict(base, grammar_source="FLPQ original"):
        raise ValueError("GPU runs differ in build or protocol")
    previous = {(r["graph"], r["repeat"]): r for r in REPORT["load"]("gpu-solver-five")}
    changed = {key for key, r in previous.items() if r["solver_grammar_sha256"] != r["grammar_sha256"]}
    samples = defaultdict(list)
    for row in REPORT["load"]("gpu-original-five"):
        key = row["graph"], row["repeat"]
        changed.remove(key)
        if (any(row[k] != previous[key][k] for k in ("expected", "cfg_bench_graph", "grammar_sha256"))
                or row["solver_grammar_sha256"] != row["grammar_sha256"]
                or not row["reference_match"] or row["pairs"] != row["expected"]):
            raise ValueError(key)
        samples[row["graph"]].append(row["solver_seconds"])
    if changed or len(samples) != 10 or any(len(v) != 5 for v in samples.values()):
        raise ValueError("Incomplete original grammar series")
    categories = list(REPORT["REPORT"]["CATEGORY"])
    for category, graph, pairs, cpu, gpu in sorted(SOLVER["collect"](), key=lambda r: categories.index(r[0])):
        original_time = REPORT["fmt"](mean(samples[graph])) if graph in samples else gpu
        yield category, graph, pairs, cpu, gpu if gpu != "-" else "Мало VRAM", original_time


def main():
    REPORT["REPORT"]["fonts"]()
    rows = list(collect())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pdf = Canvas(str(OUT), pagesize=A4, invariant=1)
    width, height = A4
    title = "Сравнение CPU и GPU на графах FLPQ"
    pdf.setTitle(title)
    pdf.setAuthor("CFRA")
    navy = "#142940"
    teal = "#00665E"

    def write(x, y, value, size, font="Body", color=navy, right=False):
        pdf.setFillColor(HexColor(color))
        pdf.setFont(font, size)
        draw = pdf.drawRightString if right else pdf.drawString
        draw(x, height - y, value)

    write(22, 36, title, 19, "Bold")
    write(22, 55, "40 графов из восьми категорий. Время решателя в секундах, среднее пяти запусков через CFG_bench.", 9.6)
    write(22, 69, "CPU — FastMatrix (CFL_adv -efbl, 4 потока). В обоих столбцах GPU — одна сборка CFRA incremental с cuBool.", 9.6)
    write(22, 83, "Для Java points-to и анализа алиасов C на CPU и в первом столбце GPU использована переписанная грамматика.", 9.6)
    write(22, 97, "На остальных 30 графах грамматика одна, поэтому в обоих столбцах GPU приведён один и тот же замер.", 9.6)
    write(22, 115, "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГБ)", 9.6, "Bold", "#235670")
    top = 127
    for column, lines in enumerate([("Категория FLPQ",), ("Граф",), ("Эталон, пар",),
                                    ("CPU, с", "все опции"), ("GPU, с", "с переписыванием"),
                                    ("GPU, с", "без переписывания")]):
        left, right = EDGES[column:column + 2]
        pdf.setFillColor(HexColor(teal if column == 5 else navy))
        pdf.rect(left, height - top - 32, right - left, 32, stroke=0, fill=1)
        x = left + 6 if column < 2 else right - 6
        write(x, top + (20 if len(lines) == 1 else 13), lines[0], 9, "Bold", "#FFFFFF", column >= 2)
        if len(lines) == 2:
            write(x, top + 25, lines[1], 7.1, "Body", "#FFFFFF", True)
    top += 32
    step = (height - 24 - top) / len(rows)
    for i, row in enumerate(rows):
        if i % 2 == 0:
            pdf.setFillColor(HexColor("#EDF3F7"))
            pdf.rect(22, height - top - step, width - 44, step, stroke=0, fill=1)
        if i and rows[i-1][0] != row[0]:
            pdf.setStrokeColor(HexColor("#AEC5D3"))
            pdf.setLineWidth(0.55)
            pdf.line(22, height - top, width - 22, height - top)
        for column, value in enumerate(row):
            left, right = EDGES[column:column + 2]
            color = "#934217" if value == "Мало VRAM" else navy
            if pdfmetrics.stringWidth(value, "Body", 8.9) > right - left - 10:
                raise ValueError(value)
            write(left + 6 if column < 2 else right - 6, top + step / 2 + 3, value, 8.9,
                  color=color, right=column >= 2)
        top += step
    pdf.save()
    print(OUT)


if __name__ == "__main__":
    main()

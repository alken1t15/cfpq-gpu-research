"""Build the expanded FLPQ table from the archived timings and exact checks."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "output/pdf/cfpq-flpq-table-extended.pdf"
REPORT = runpy.run_path(str(HERE / "make-cache-report.py"))
load, fmt, wall, integer = (REPORT[k] for k in ("load", "fmt", "wall", "integer"))
CATEGORY = {
    "biological_uniprot": "Биология (UniProt)",
    "context_sensitive_data_flow": "Потоки данных",
    "data_provenance": "Происхождение данных",
    "field_sensitive_alias": "Алиасы с учётом полей",
    "java_points_to": "Java points-to",
    "name_resolution": "Разрешение имён",
    "rdf": "RDF",
}
SIDES = ("cpu", "gpu")
HEADER = ("Категория FLPQ", "Граф", "Эталон, пар", "CPU, с", "GPU, с")


def previous():
    table = REPORT["measurements"]("compact-indexed", "f7b618ad")[0]
    for g, tag in [("tradebeans", "cpu"), ("tradesoap", "cpu"), ("jython", "cpu"), ("gson", "smallcpu")]:
        runs = [r for r in load("compact-indexed-" + tag) if r["graph"] == g and r["phase"] == "measure"]
        if len(runs) != 2:
            raise ValueError(g)
        for r in runs:
            for v in r["variants"].values():
                # The two original runners recorded counts in different formats.
                if tag == "cpu":
                    ok = r["comparable"] and v["pairs"] == r["expected"]
                else:
                    ok = v["ok"] and v["counts"] == [str(r["expected"])]
                if not ok or v["exit_code"] != 0:
                    raise ValueError(g)
        table[g] = (CATEGORY["java_points_to"], g, integer(runs[0]["expected"]), *(wall(runs, k) for k in SIDES))
    for r in load("compact-indexed-outside"):
        g, ref, gpu = r["graph"], r["expected"], r["gpu"]
        category = CATEGORY[Path(r["grammar"]).stem]
        if gpu["completed"] != (g == "jackson") or (gpu["completed"] and gpu["pairs"] != ref):
            raise ValueError(g)
        table[g] = (category, g, integer(ref) if ref is not None else "-", None,
                    gpu["wall_seconds"] if gpu["completed"] else None)
    if len(table) != 23:
        raise ValueError("Incomplete original selection")
    return table


def manifest(tag):
    return json.loads((HERE / f"{tag}-builds.json").read_text(encoding="utf-8"))


def added():
    stock = manifest("compact-indexed-smallcpu")
    exact = manifest("more-pairs-exact")
    checks = {r["graph"]: r for r in load("more-pairs-exact")}
    if len(checks) != 13 or set(checks) != set(exact["graphs"]):
        raise ValueError("Incomplete checks")
    for stage in ("local", "catalog"):
        tag = "more-pairs-" + stage
        test = manifest(tag)
        for key in ("cpu", "gpu", "libraries", "cpu_source", "modes"):
            if not stock[key] == test[key] == exact[key]:
                raise ValueError(key)
        if (test["timeout"], test["cpu_as_mib"]) != (300, 6400):
            raise ValueError("Resource limits")
        if sha256((HERE / f"{tag}.jsonl").read_bytes()).hexdigest() != exact["inputs"][stage]:
            raise ValueError(tag)
        rows = load(tag)
        if {r["graph"] for r in rows} != set(test["graphs"]):
            raise ValueError("Graph list")
        for i, g in enumerate(test["graphs"]):
            runs = [r for r in rows if r["graph"] == g]
            first, check = runs[0], checks.pop(g)
            inputs = {k: v for k, v in first.items() if k not in ("phase", "pair", "order", "comparable", "variants")}
            label = CATEGORY[first["category"]]
            ref = integer(first["expected"])
            if g == "guava":
                if len(runs) != 1 or first["phase"] != "warmup" or check["exports"] or any(
                        v["completed"] or v["exit_code"] != 1 for v in first["variants"].values()):
                    raise ValueError(g)
                yield label, g, ref, None, None
                continue
            if len(runs) != 3:
                raise ValueError(g)
            for n, r in enumerate(runs):
                order = SIDES[::-1] if (i + n) % 2 else SIDES
                if (r["pair"] != n or tuple(r["order"]) != order or not r["comparable"]
                        or r["phase"] != ("measure" if n else "warmup")
                        or any(r[k] != v for k, v in inputs.items())):
                    raise ValueError((g, n))
                for side in SIDES:
                    v = r["variants"][side]
                    if (not v["reference_match"] or not v["completed"] or v["exit_code"] != 0
                            or v["pairs"] != first["expected"] or v["wall_seconds"] <= 0):
                        raise ValueError((g, side))
            exports = check["exports"]
            if (not check["reference_sha256"] or not exports["cpu"] or exports["cpu"] != exports["gpu"]
                    or any(check[k + "_export"]["exit_code"] != 0 for k in SIDES)):
                raise ValueError(g)
            yield label, g, ref, *(wall(runs[1:], k) for k in SIDES)
    if checks:
        raise ValueError("Unmatched exports")


def table_rows():
    table = previous()
    for row in added():
        if row[1] in table:
            raise ValueError(row)
        table[row[1]] = row
    categories = list(REPORT["CATEGORY"])
    rows = sorted(table.values(), key=lambda row: categories.index(row[0]))
    return [(label, g, ref, *(fmt(t) if t is not None else "-" for t in times))
            for label, g, ref, *times in rows]

def draw(rows, note=None, header_lines=None):
    REPORT["fonts"]()
    OUT.parent.mkdir(exist_ok=True, parents=True)
    pdf = Canvas(str(OUT), pagesize=A4, pageCompression=1, invariant=1)
    title = "Сравнение CPU и GPU на графах FLPQ"
    pdf.setTitle(title)
    pdf.setAuthor("CFRA")
    w, h = A4
    left = 30
    navy = "#142940"
    divider = "#BACEDC"

    def line(offset, value, size=10.4, font="Body", ink=navy):
        if pdfmetrics.stringWidth(value, font, size) > w - 2 * left:
            raise ValueError(value)
        pdf.setFillColor(HexColor(ink))
        pdf.setFont(font, size)
        pdf.drawString(left, h - offset, value)

    line(43, title, 20, "Bold")
    if header_lines is None:
        line(63, f"В исходной выборке восемь категорий FLPQ, по два графа в каждой. В расширенной выборке {len(rows)} графов.")
        line(77, "На CPU запущен FastMatrix (CFL_adv -t -efbl), на GPU — CFRA в режиме incremental с cuBool.")
        line(91, "В таблице приведены медианы полного времени запуска в секундах. Для jackson указан один запуск на GPU.")
        line(105, "Прочерк означает, что данных нет.")
        extra = 14 if note else 0
        if note:
            line(119, note)
        line(125 + extra, "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГБ), CUDA 12.4",
             10, "Bold", "#235670")
        top = h - 138 - extra
    else:
        for index, value in enumerate(header_lines):
            offset = 63 + 15 * index
            if index == len(header_lines) - 1:
                line(offset + 5, value, 10, "Bold", "#235670")
            else:
                line(offset, value)
        top = h - offset - 18
    row_height = min(22, (top - 25 - 30) / len(rows))
    edges = [left, 172, 335, 429, 497, w - left]
    for i, values in enumerate([HEADER] + rows):
        height = row_height if i else 25
        pdf.setFillColor(HexColor(navy if not i else ("#EDF3F7" if i % 2 else "#FFFFFF")))
        pdf.rect(left, top - height, w - 2 * left, height, stroke=0, fill=1)
        if i > 1 and values[0] != rows[i-2][0]:
            pdf.setStrokeColor(HexColor(divider))
            pdf.setLineWidth(.55)
            pdf.line(left, top, w - left, top)
        font, size = ("Body", 9.6) if i else ("Bold", 10)
        pdf.setFont(font, size)
        pdf.setFillColor(HexColor(navy if i else "#FFFFFF"))
        for k, value in enumerate(values):
            if pdfmetrics.stringWidth(value, font, size) > edges[k+1] - edges[k] - 16:
                raise ValueError(value)
            y = top - height / 2 - size * .34
            if k < 2:
                pdf.drawString(edges[k] + 8, y, value)
            else:
                pdf.drawRightString(edges[k+1] - 8, y, value)
        top -= height
    pdf.setStrokeColor(HexColor(divider))
    pdf.setLineWidth(.65)
    pdf.line(left, top, w - left, top)
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    draw(table_rows())
    print(OUT)

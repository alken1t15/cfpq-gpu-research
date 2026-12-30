"""Render completed solver-only series without rerunning the benchmark."""
import csv
import json
from pathlib import Path

from flpq_runtime import sha

CATEGORIES = {
    "biological_uniprot": "Биология (UniProt)",
    "c_alias_analysis": "Анализ алиасов C",
    "context_sensitive_data_flow": "Потоки данных",
    "data_provenance": "Происхождение данных",
    "field_sensitive_alias": "Алиасы с учётом полей",
    "java_points_to": "Java points-to",
    "name_resolution": "Разрешение имён",
    "rdf": "RDF",
}


def prepare_pdf():
    import sys
    from importlib.util import find_spec

    if find_spec("reportlab") is None and sys.platform == "linux":
        import subprocess
        import venv
        from flpq_runtime import CPU

        version = f"{sys.version_info.major}.{sys.version_info.minor}"
        env = CPU.parent / f"pdf-{version}"
        packages = env / "lib" / f"python{version}" / "site-packages"
        sys.path.append(str(packages))
        if find_spec("reportlab") is None:
            print("Installing ReportLab in", env, flush=True)
            venv.EnvBuilder(with_pip=True).create(env)
            subprocess.run([env / "bin/python", "-m", "pip", "install", "--only-binary=:all:",
                            "reportlab==4.4.10"], check=True)
            from importlib import invalidate_caches
            invalidate_caches()
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError as error:
        raise ValueError(f"Install ReportLab to generate PDF: {error}") from error

    for base, regular, bold in (
        ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation2", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
        ("C:/Windows/Fonts", "arial.ttf", "arialbd.ttf"),
    ):
        if all((Path(base) / name).is_file() for name in (regular, bold)):
            pdfmetrics.registerFont(TTFont("Body", str(Path(base) / regular)))
            pdfmetrics.registerFont(TTFont("Bold", str(Path(base) / bold)))
            break
    else:
        raise ValueError("Install DejaVu Sans, Liberation Sans or Arial")


def render(folder):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfgen.canvas import Canvas

    complete = json.loads((folder / "completed.json").read_text())
    for name in ("manifest.json", "summary.csv", "results.jsonl"):
        if complete[name] != sha(folder / name):
            raise ValueError(f"{name} changed after the run")
    meta = json.loads((folder / "manifest.json").read_text())
    if meta["schema"] != "cfg-bench-solver-v1" or meta["repeats"] != 5:
        raise ValueError("This report requires five internal solver measurements")
    with (folder / "summary.csv").open(newline="", encoding="utf-8") as src:
        rows = list(csv.DictReader(src))
    if len(rows) != len(meta["tasks"]):
        raise ValueError("Incomplete series")
    rows.sort(key=lambda r: list(CATEGORIES).index(r["category"]))
    pdf = folder / "comparison.pdf"
    doc = Canvas(str(pdf), pagesize=A4)
    doc.setTitle("Сравнение CPU и GPU на графах FLPQ")
    width, height = A4
    navy, teal, gray = "#142F48", "#00695E", "#45596C"
    left, right = 23, width - 23
    columns = (29, 152, 284, 423, 496, right - 6)

    def label(x, y, value, size=8.5, color=navy, bold=False, align_right=False, maximum=None):
        font = "Bold" if bold else "Body"
        if maximum:
            size *= min(1, maximum / max(1, pdfmetrics.stringWidth(value, font, size)))
        doc.setFillColor(HexColor(color))
        doc.setFont(font, size)
        (doc.drawRightString if align_right else doc.drawString)(x, y, value)

    def cell(row, side):
        if row[side + "_status"] == "not_requested":
            return "—"
        if row[side + "_status"] != "ok":
            omitted = int(row.get(side + "_omitted", 0))
            if omitted:
                return f"сбой ({5-omitted}/5)"
            return "сбой"
        return f"{float(row[side + '_mean_s']):.6f}".replace(".", ",")

    hw = meta["hardware"]
    equipment = hw["cpu"].replace("(R)", "").replace("(TM)", "")
    if hw.get("gpu"):
        equipment += "   /   " + "   /   ".join(hw["gpu"])
    sections = []
    for row in rows:
        if not sections or (len(sections[-1]) >= 36 and sections[-1][-1]["graph"] != row["graph"]):
            sections.append([])
        sections[-1].append(row)
    for page, section in enumerate(sections, 1):
        label(left, height - 42, "Сравнение CPU и GPU на графах FLPQ", 19, navy, True)
        label(left, height - 63, "Среднее время решателя за пять запусков, с.   FastMatrix (CFL_adv) и CFRA (incremental).", 9, gray)
        label(left, height - 79, equipment, 8.5, gray, maximum=right - left)
        y = height - 112
        doc.setFillColor(HexColor(navy))
        doc.rect(left, y - 6, right - left, 22, fill=1, stroke=0)
        for i, title in enumerate(("Категория FLPQ", "Граф", "Грамматика", "Эталон, пар", "CPU, с", "GPU, с")):
            label(columns[i], y + 1, title, 8.4, "#FFFFFF", True, i >= 3)
        prev = None
        for i, row in enumerate(section):
            y -= 18
            if i % 2 == 0:
                doc.setFillColor(HexColor("#EFF5F8"))
                doc.rect(left, y - 5, right - left, 18, fill=1, stroke=0)
            category = row["category"]
            if category != prev:
                label(columns[0], y, CATEGORIES[category], 8.3, teal, True, maximum=118)
            prev = category
            label(columns[1], y, row["graph"], maximum=126)
            label(columns[2], y, "исходная" if row["mode"] == "original" else "переписана", 8.2, gray)
            label(columns[3], y, f"{int(row['expected']):,}".replace(",", " "), align_right=True)
            for pos, side in ((4, "cpu"), (5, "gpu")):
                label(columns[pos], y, cell(row, side), 8.5, navy, align_right=True, maximum=66)
        footer = "CFG_bench   /   FLPQ 6.0.0"
        if meta.get("no_checks"):
            footer += "   /   Только время. Число пар и координаты не сверялись."
        label(left, 32, footer, 8.4, gray, True)
        label(right, 32, f"{page} / {len(sections)}", 8.4, gray, align_right=True)
        doc.showPage()
    doc.save()
    print(pdf)

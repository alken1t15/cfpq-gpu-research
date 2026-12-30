"""Join the latest saved FastMatrix runs to GPU tasks. No benchmark or network access."""
import csv
import json
from io import BytesIO
from statistics import mean, stdev
from pathlib import Path

from verify import DATA, ROOT, load, require
from plot import CATEGORIES, PNG, fmt, table

LABELS = {"exact": "Пары", "counts_only": "Число", "missing": "—"}
CPU = DATA / "cpu.json"


def compare():
    graphs, gpu = load()
    meta = json.loads((DATA / "manifest.json").read_text())
    archive = json.loads(CPU.read_text())
    require(archive["command"] == ["-t", "-a", "CFL_adv", "-efbl"], "CPU flags")
    require(archive["timer"] == "adapter.run" and meta["timers"]["gpu"] == "SolverTime", "timers")
    require(archive["cpu"] == meta["hardware"]["cpu"], "processor")
    for field in ("threads", "warmup", "timeout", "cpu_as_mib"):
        require(archive[field] == meta[field], field)
    tasks = {(r["graph"], r["mode"]): r for r in meta["tasks"]}
    cpu = {}
    for r in archive["tasks"]:
        key = r["graph"], r["mode"]
        require(key not in cpu, key)
        t = tasks[key]
        for field in ("grammar", "grammar_sha256", "graph_sha256", "vertices", "archive_sha256", "expected"):
            require(r[field] == t[field], (key, field))
        require(r["last_run_msk"][:10] == archive["sources"][r["source"]]["date"], key)
        require(r["check"] in ("counts_only", "exact"), key)
        if r["check"] == "exact":
            require(r["pairs_sha256"] == t["pairs_sha256"], key)
        require([v["repeat"] for v in r["runs"]] == [1, 2, 3, 4, 5], key)
        require(all(v["pairs"] == t["expected"] and v["solver_seconds"] > 0 for v in r["runs"]), key)
        cpu[key] = r

    primary, extra, details = [], [], []
    graphs.sort(key=lambda g: list(CATEGORIES).index(g["category"]))
    for graph in graphs:
        g = graph["graph"]
        modes = ["rewritten", "original"] if (g, "rewritten") in tasks else ["original"]
        for mode in modes:
            t, c = tasks[g, mode], cpu.get((g, mode))
            times = [r["solver_seconds"] for r in c["runs"]] if c else []
            seconds = mean(times) if times else None
            row = dict(graph=g, category=t["category"], mode=mode, grammar=t["grammar"],
                       expected=t["expected"], primary=mode == modes[0],
                       cpu_source=c["source"] if c else "", cpu_last_msk=c["last_run_msk"] if c else "",
                       cpu_check=c["check"] if c else "missing", cpu_s=seconds,
                       cpu_sd_s=stdev(times) if times else None)
            for variant in meta["commands"]:
                cell = gpu[g, mode, variant]
                value = cell.get("seconds")
                ratio = seconds / value if seconds and value else None
                details.append(dict(row, variant=variant, gpu_status=cell["status"],
                                    gpu_s=value, gpu_sd_s=cell["sd_s"], cpu_over_gpu=ratio))
            for variant in ("Am", "31"):
                row[variant] = gpu[g, mode, variant]["seconds"]
            (primary if row["primary"] else extra).append(row)
    require(len(primary) == 40 and len(extra) == 10 and len(details) == 1650, "table size")
    with (DATA / "cpu-gpu.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(details[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(details)
    return primary, extra


def stats(rows):
    valid = [r for r in rows if r["cpu_s"] is not None]
    cpu, am, full = [sum(r[k] for r in valid) for k in ("cpu_s", "Am", "31")]
    return len(valid), cpu, am, full, sum(r["cpu_s"] > r["Am"] for r in valid)


def number(x):
    return fmt(x, 4) if x is not None else "—"


def parts(r, *, details=True):
    date = r["cpu_last_msk"]
    checks = [date[8:10]+"."+date[5:7] if date else "—", LABELS[r["cpu_check"]]] if details else []
    return [r["graph"], f"{r['expected']:,}".replace(",", " "),
            *checks,
            number(r["cpu_s"]), number(r["Am"]), number(r["31"]),
            (fmt(r["cpu_s"]/r["Am"], 2)+"×") if r["cpu_s"] is not None else "—"]


def draw_table(rows):
    body, borders = [], []
    for i, r in enumerate(rows):
        if i and rows[i-1]["category"] != r["category"]:
            borders.append(i)
        values = parts(r)
        if r["cpu_s"]:
            values[-1] = (values[-1], r["cpu_s"] / r["Am"], "ratio")
        body.append(values)
    table("cpu_gpu", "FastMatrix на CPU и CFRA на GPU",
          "Средние пяти запусков, с. При CPU / -Am выше 1× быстрее GPU. Дата и вид проверки относятся к CPU.",
          ["Граф", "Эталон, пар", "Дата", "Проверка", "CPU, с", "GPU -Am, с", "GPU 31, с", "CPU / -Am"],
          [239, 133, 71, 103, 99, 110, 106, 112], body, borders)


def markdown(primary, extra):
    lines = []
    for name, rows in (("Основные 40 графов", primary), ("Дополнительные исходные грамматики", extra)):
        lines.extend([f"## {name}", ""])
        if rows is extra:
            lines.extend(["Эти десять задач показаны отдельно. В основной сумме каждый граф учтён один раз.", ""])
        lines.extend(["| Категория | Граф | Эталон, пар | Дата CPU | Сверка CPU | CPU, с | GPU -Am, с | GPU 31, с | CPU / -Am |",
                      "|---|---|---:|---|---|---:|---:|---:|---:|"])
        for r in rows:
            g, *values = parts(r)
            lines.append(f"| {CATEGORIES[r['category']]} | [{g}](results/markdown/{g}.md) | "
                         + " | ".join(values) + " |")
        lines.append("")
    doc = ROOT / "CPU_GPU.md"
    intro = doc.read_text(encoding="utf-8").split("<!-- tables -->")[0]
    doc.write_text(intro + "<!-- tables -->\n\n" + "\n".join(lines), encoding="utf-8", newline="\n")


def pdf(primary):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject

    for name, variant in (("Regular", ""), ("Bold", "-Bold")):
        filename = f"DejaVuSans{variant}.ttf"
        path = Path("/usr/share/fonts/truetype/dejavu") / filename
        pdfmetrics.registerFont(TTFont(name, str(path) if path.exists() else filename))
    width, height = 738, 1044
    navy, muted, teal = "#102f48", "#425c73", "#007261"
    cover = BytesIO()
    doc = Canvas(cover, pagesize=(width, height), invariant=1)
    doc.setTitle("FLPQ | FastMatrix на CPU и CFRA на GPU")
    doc.setAuthor("CFRA")

    def text(x, y, s, size=10, color=navy, bold=False, right=False, limit=None):
        face = "Bold" if bold else "Regular"
        require(pdfmetrics.stringWidth(s, face, size) <= (limit or width-2*26), s)
        doc.setFillColor(HexColor(color))
        doc.setFont(face, size)
        (doc.drawRightString if right else doc.drawString)(x, height-y, s)

    def stripe(y, color, h):
        doc.setFillColor(HexColor(color))
        doc.rect(26, height-y-h, width-52, h, fill=1, stroke=0)

    row_height = 16

    def grid(y, headings, data, widths):
        require(sum(widths) == width-52, "column widths")
        for i, row in enumerate([headings] + data):
            top = y + row_height*i
            if i == 0 or i % 2:
                stripe(top, navy if i == 0 else "#edf3f7", row_height)
            x = 26
            for j, (s, w) in enumerate(zip(row, widths, strict=True)):
                ink = "#ffffff" if i == 0 else navy
                if i and s.endswith("×"):
                    ink = teal if float(s[:-1].replace(",", ".")) > 1 else "#9a451c"
                text(x+w-5 if j else x+5, top+11.3, s, 9.6, ink, not i or s.endswith("×"), j>0, w-9)
                x += w

    text(26, 26, "CFRA    /    FLPQ 6.0.0    /    CPU + GPU", 9.5, teal, True)
    text(width-26, 26, "ДЕКАБРЬ  2026", 9.5, muted, True, True)
    text(26, 55, "FastMatrix на CPU и CFRA на GPU", 21, navy, True)
    text(26, 75, "Для Java points-to и анализа алиасов C выбрана грамматика Муравьёва из FLPQ_Data. Для остальных — исходная.", 10.2, muted)
    text(26, 90, "Время решателя в секундах, среднее пяти запусков. Отношение CPU / -Am выше 1× означает, что GPU быстрее.", 10.2, muted)
    headers = ["Граф", "Эталон, пар", "CPU, с", "GPU -Am, с", "GPU 31, с", "CPU / -Am"]
    grid(103, headers, [parts(r, details=False) for r in primary], [188, 109, 90, 104, 98, 97])
    n, cpu, am, full, wins = stats(primary)
    text(26, 780, f"Сумма средних по {n} графам    ·    CPU {fmt(cpu)} с    /    GPU -Am {fmt(am)} с    /    GPU 31 {fmt(full)} с", 12, teal, True)
    text(26, 798, f"GPU -Am быстрее на {wins} графах из {n}. Для apache и arch нет замеров CPU с выбранной грамматикой.")
    text(26, 828, "Сравнение по категориям FLPQ", 15, navy, True)
    text(26, 845, "В суммы входят графы с замерами CPU и GPU на одной грамматике. Последний столбец показывает отношение сумм.", 10, muted)
    totals = []
    for key, title in CATEGORIES.items():
        subset = [r for r in primary if r["category"] == key]
        n, cpu, am, full, wins = stats(subset)
        totals.append([title, f"{n} из {len(subset)}", *([fmt(cpu), fmt(am), fmt(full), f"{wins} из {n}",
                       fmt(cpu/am, 2)+"×"] if n else ["—"]*5)])
    grid(855, ["Категория", "Графы", "CPU, с", "GPU -Am, с", "GPU 31, с", "-Am быстрее", "CPU / -Am"],
         totals, [171, 75, 84, 94, 86, 90, 86])
    stripe(1010, "#adc3d0", 1)
    text(26, 1026, "Intel Core i7-11370H    /    NVIDIA GeForce RTX 3060 Laptop GPU, 6 ГиБ    /    CFG_bench", 9, muted)
    doc.showPage()
    doc.save()
    combined = PdfWriter()
    combined.append(cover, outline_item="CPU и GPU")
    combined.append(str(DATA / "comparison.pdf"), outline_item="33 конфигурации GPU")
    combined.write(str(DATA / "full.pdf"))

    # Reuse the archived overview, preserving the original embedded fonts and table cells.
    brief = PdfWriter()
    brief.add_metadata({"/Title": "FLPQ | Сравнение CPU и GPU и вклад оптимизаций GPU"})
    first = brief.add_page(PdfReader(cover).pages[0])
    folio = BytesIO()
    stamp = Canvas(folio, pagesize=(width, height), invariant=1)
    stamp.setFont("Bold", 9)
    stamp.setFillColor(HexColor(muted))
    stamp.drawRightString(width-26, 18, "1  /  4")
    stamp.save()
    first.merge_page(PdfReader(folio).pages[0])
    first.scale_to(*A4)
    brief.add_outline_item("CPU и GPU", 0)
    source = PdfReader(DATA / "comparison.pdf")
    for index in range(1, 4):
        page = brief.add_page(source.pages[index-1])
        content = page.get_contents().get_data()
        old = f"({index}  /  {len(source.pages)}) Tj".encode()
        new = f"({index+1}  /  4) Tj".encode()
        require(content.count(old) == 1, "overview page number")
        # The last text run points to detailed pages omitted in the short PDF.
        # Keep its second sentence about the Markdown archive.
        prefix, marker, tail = content.replace(old, new).rpartition(b" TL (")
        require(marker and tail.count(b". ") == 1 and b" Markdown.) Tj" in tail, "overview note")
        stream = DecodedStreamObject()
        stream.set_data(prefix + marker + tail.split(b". ", 1)[1])
        page.replace_contents(stream)
        page.compress_content_streams()
    brief.add_outline_item("Вклад оптимизаций GPU", 1)
    brief.write(str(DATA / "cpu-gpu.pdf"))


if __name__ == "__main__":
    primary, extra = compare()
    draw_table(primary)
    markdown(primary, extra)
    pdf(primary)
    print("Comparable graphs, CPU, -Am, 31, -Am wins:", stats(primary))

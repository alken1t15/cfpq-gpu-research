"""Join the latest saved FastMatrix runs to GPU tasks. No benchmark or network access."""
import csv
import json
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


def parts(r):
    date = r["cpu_last_msk"]
    return [r["graph"], f"{r['expected']:,}".replace(",", " "),
            date[8:10]+"."+date[5:7] if date else "—", LABELS[r["cpu_check"]],
            number(r["cpu_s"]), number(r["Am"]), number(r["31"]),
            (fmt(r["cpu_s"]/r["Am"], 2)+"×") if date else "—"]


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


def pdf(primary, extra):
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from pypdf import PdfWriter

    for name, variant in (("Regular", ""), ("Bold", "-Bold")):
        filename = f"DejaVuSans{variant}.ttf"
        path = Path("/usr/share/fonts/truetype/dejavu") / filename
        pdfmetrics.registerFont(TTFont(name, str(path) if path.exists() else filename))
    width, height = 738, 966
    navy, muted, teal = "#102f48", "#425c73", "#007261"
    doc = Canvas(str(DATA / "cpu-gpu.pdf"), pagesize=(width, height), invariant=1)
    doc.setTitle("FLPQ | FastMatrix на CPU и CFRA на GPU")
    doc.setAuthor("CFRA")

    def text(x, y, s, size=10, color=navy, bold=False, right=False, limit=None):
        face = "Bold" if bold else "Regular"
        require(pdfmetrics.stringWidth(s, face, size) <= (limit or width-2*26), s)
        doc.setFillColor(HexColor(color))
        doc.setFont(face, size)
        (doc.drawRightString if right else doc.drawString)(x, height-y, s)

    def stripe(y, color, h=17):
        doc.setFillColor(HexColor(color))
        doc.rect(26, height-y-h, width-52, h, fill=1, stroke=0)

    def grid(y, headings, data, widths):
        require(sum(widths) == width-52, "column widths")
        for i, row in enumerate([headings] + data):
            top = y + 17*i
            if i == 0 or i % 2:
                stripe(top, navy if i == 0 else "#edf3f7")
            x = 26
            for j, (s, w) in enumerate(zip(row, widths, strict=True)):
                ink = "#ffffff" if i == 0 else navy
                if i and s.endswith("×"):
                    ink = teal if float(s[:-1].replace(",", ".")) > 1 else "#9a451c"
                text(x+w-5 if j else x+5, top+11.8, s, 9.2, ink, not i or s.endswith("×"), j>0, w-9)
                x += w

    def heading(n, title, first, second):
        text(26, 31, "CFRA    /    FLPQ 6.0.0    /    CPU + GPU", 9.5, teal, True)
        text(width-26, 31, "ДЕКАБРЬ  2026", 9.5, muted, True, True)
        text(26, 65, title, 21, navy, True)
        text(26, 88, first, 10.2, muted)
        text(26, 104, second, 10.2, muted)
        stripe(917, "#adc3d0", 1)
        text(26, 939, "Intel Core i7-11370H    /    NVIDIA GeForce RTX 3060 Laptop GPU, 6 ГиБ    /    CFG_bench", 9, muted)
        text(width-26, 939, f"{n} / 2", 9, muted, True, True)

    headers = ["Граф", "Эталон, пар", "Дата CPU", "Сверка", "CPU, с", "GPU -Am, с", "GPU 31, с", "CPU / -Am"]
    widths = [154, 88, 63, 63, 73, 82, 78, 85]
    heading(1, "FastMatrix на CPU и CFRA на GPU",
            "Для Java points-to и анализа алиасов C выбрана грамматика Муравьёва из FLPQ_Data. Для остальных — исходная.",
            "Время решателя в секундах, среднее пяти запусков. Отношение CPU / -Am выше 1× означает, что GPU быстрее.")
    grid(120, headers, [parts(r) for r in primary], widths)
    n, cpu, am, full, wins = stats(primary)
    text(26, 843, f"Сумма средних по {n} графам    ·    CPU {fmt(cpu)} с    /    GPU -Am {fmt(am)} с    /    GPU 31 {fmt(full)} с", 12, teal, True)
    text(26, 866, f"GPU -Am быстрее на {wins} графах из {n}. Время CPU для apache и arch на нужной грамматике отсутствует.")
    text(26, 884, "«Пары» — сверены координаты CPU. «Число» — подтверждено только количество пар. На GPU сверены координаты.")
    text(26, 902, "Даты относятся к последнему повтору CPU. Замеры CPU и GPU выполнены в разные дни.", 9.6, muted)
    doc.showPage()

    heading(2, "Сравнение по категориям FLPQ",
            "В суммы включены графы с пятью успешными запусками обоих решателей на одинаковых входных данных.",
            "Столбец «Быстрее» показывает, на скольких графах GPU -Am опередил CPU. В строках с прочерком нет базы CPU.")
    totals = []
    for key, title in CATEGORIES.items():
        subset = [r for r in primary if r["category"] == key]
        n, cpu, am, full, wins = stats(subset)
        totals.append([title, f"{n} из {len(subset)}", *([fmt(cpu), fmt(am), fmt(full), f"{wins} из {n}",
                       fmt(cpu/am, 2)+"×"] if n else ["—"]*5)])
    grid(122, ["Категория", "Графы", "CPU, с", "GPU -Am, с", "GPU 31, с", "Быстрее", "CPU / -Am"],
         totals, [181, 75, 84, 94, 86, 80, 86])
    text(26, 314, "Точность проверки CPU", 15, navy, True)
    for i, (check, label) in enumerate([("exact", "Сверены координаты"), ("counts_only", "Сверено количество")]):
        n, cpu, am, full, wins = stats([r for r in primary if r["cpu_check"] == check])
        text(26, 338+20*i, f"{label}  ·  {n} графов     CPU {fmt(cpu)} с     GPU -Am {fmt(am)} с     GPU 31 {fmt(full)} с", 10.5)
    text(26, 403, "Дополнительные исходные грамматики", 15, navy, True)
    text(26, 425, "Эти графы уже учтены с грамматикой Муравьёва на первой странице. Повторно в суммы они не входят.", 10, muted)
    grid(444, headers, [parts(r) for r in extra], widths)
    text(26, 678, "Методика", 15, navy, True)
    for i, line in enumerate([
        "CPU — FastMatrix, CFL_adv -t -efbl, 4 потока OpenMP, лимит адресного пространства 6 400 МиБ.",
        "GPU — CFRA incremental с cuBool. Режим -Am разрешает 13 опций планировщика, режим 31 — все 17.",
        "Таймеры adapter.run и SolverTime исключают чтение файлов и подготовку входных матриц.",
        "Лимит на процесс — 300 с. Каждый повтор выполнялся отдельным процессом без дополнительного прогрева.",
        "Для CPU взята последняя доступная пятёрка повторов для каждого графа и файла грамматики за 21–27 декабря.",
        "Для GPU использована серия 28–30 декабря. SHA256 входных графов и грамматик совпадают в каждой паре.",
        "Сборки CFG_bench менялись. В этой таблице сопоставлены разные серии измерений CPU и GPU.",
        "Время округлено до четырёх знаков после запятой. Суммы и отношения вычислены до округления.",
    ]):
        text(26, 704+24*i, line, 10.2)
    doc.showPage()
    doc.save()
    combined = PdfWriter()
    for name, title in [("cpu-gpu.pdf", "CPU и GPU"), ("comparison.pdf", "33 конфигурации GPU")]:
        combined.append(str(DATA / name), outline_item=title)
    combined.write(str(DATA / "full.pdf"))


if __name__ == "__main__":
    primary, extra = compare()
    draw_table(primary)
    markdown(primary, extra)
    pdf(primary, extra)
    print("Comparable graphs, CPU, -Am, 31, -Am wins:", stats(primary))

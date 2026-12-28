"""Read a completed GPU group series and build the PDF and per-graph Markdown."""
import csv
import json
from pathlib import Path

from flpq_report import CATEGORIES
from flpq_runtime import sha

MODES = {"original": "Исходная", "rewritten": "Переписанная"}
IDS = [str(n) for n in range(32)] + ["Am"]
TITLES = ["Пропуск операций", "Правила грамматики", "Произведения", "Дельты", "Хранение и слияние"]


def number(value, digits=6, signed=False):
    if value in ("", None):
        return "-"
    return format(float(value), ("+" if signed else "") + f".{digits}f").replace(".", ",")


def label(key):
    return "-Am" if key == "Am" else key


def group_names(row):
    return {"none": "нет", "control": "контроль"}.get(row["groups"], row["groups"])


def load(folder):
    complete = json.loads((folder / "completed.json").read_text())
    for name in ("manifest.json", "results.jsonl", "summary.csv", "effects.csv", "best.csv", "grammars.csv"):
        if sha(folder / name) != complete[name]:
            raise ValueError(f"{name} changed after the group experiment")
    meta = json.loads((folder / "manifest.json").read_text())
    if meta["schema"] != "cfg-bench-groups-v1" or meta["repeats"] != 5:
        raise ValueError("Expected five rounds of the GPU group experiment")

    def read(name):
        with (folder / name).open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    graphs = {}
    for task in meta["tasks"]:
        graph = task["graph"]
        if Path(graph).name != graph or graph in ("", ".", ".."):
            raise ValueError("Invalid graph name")
        graphs.setdefault(graph, {})[task["mode"]] = {}
    for row in read("summary.csv"):
        table = graphs[row["graph"]][row["mode"]]
        key = row["variant"]
        if key in table or (bool(row["mean_s"]) != (row["status"] == "ok" and row["check"] == "exact")):
            raise ValueError(f"Invalid group summary for {row['graph']} / {key}")
        table[key] = row
    if any(set(table) != set(IDS) for modes in graphs.values() for table in modes.values()):
        raise ValueError("Missing or unexpected GPU configurations")
    effects = {(r["graph"], r["mode"], r["group"]): r for r in read("effects.csv")}
    # Older group archives stored only this particular difference in milliseconds.
    for row in effects.values():
        if "mean_saving_s" not in row:
            ms = row.pop("mean_saving_ms")
            row["mean_saving_s"] = str(float(ms) / 1000) if ms else ""
    savings = {(r["graph"], r["variant"]): r["saving_pct"] for r in read("grammars.csv")}
    return meta, graphs, effects, savings


def markdown(folder, graphs, effects, savings, letters, base):
    folder.mkdir(exist_ok=True)
    index = ["# Группы оптимизаций GPU", "",
             "Время решателя в секундах. Ссылки ведут к флагам и всем пяти повторам.", "",
             "| Граф | Грамматика | Точных из 33 | Без опций, с | -Am, с | Все группы, с | Минимум, с | Режим |",
             "|---|---|---:|---:|---:|---:|---:|---|"]
    for graph, modes in graphs.items():
        lines = [f"# {graph}", "", "[Все графы](README.md)", "",
                 "Флаги обозначают разрешённые оптимизации. Знак плюс в столбцах экономии означает ускорение. "
                 "Все значения времени указаны в секундах.", "",
                 "## Конфигурации", "", "| № | Группы | Ключ | Включённые флаги |", "|---|---|---|---|"]
        first = next(iter(modes.values()))
        for key in IDS:
            row = first[key]
            names = row["options"].split(",")
            flags = [*base, "middle"] if key == "Am" else names
            short = "-" + "".join(letters[n] for n in names)
            lines.append(f"| {label(key)} | {group_names(row)} | `{short}` | {', '.join(flags)} |")
        if len(modes) == 2:
            lines += ["", "## Замена грамматики", "",
                      "| № | Исходная, с | Переписанная, с | Экономия, % |", "|---|---:|---:|---:|"]
            for key in IDS:
                lines.append(f"| {label(key)} | {number(modes['original'][key]['mean_s'])} | "
                             f"{number(modes['rewritten'][key]['mean_s'])} | {number(savings[graph, key], 2, True)} |")
        for mode, data in modes.items():
            valid = [k for k in IDS if data[k]["mean_s"]]
            best = min(valid, key=lambda k: float(data[k]["mean_s"])) if valid else None
            index.append(f"| [{graph}]({graph}.md) | {MODES[mode]} | {len(valid)} | "
                         f"{number(data['0']['mean_s'])} | {number(data['Am']['mean_s'])} | "
                         f"{number(data['31']['mean_s'])} | {number(data[best]['mean_s']) if best else '-'} | "
                         f"{label(best) if best else '-'} |")
            lines += ["", f"## {MODES[mode]} грамматика", "",
                      f"`{data['0']['grammar']}` · Эталонных пар {data['0']['expected']}. "
                      "SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.", "",
                      "| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
            for key in IDS:
                row = data[key]
                values = [number(row[c], 9) for c in ("s1", "s2", "s3", "s4", "s5", "mean_s", "sd_s")]
                lines.append(f"| {label(key)} | " + " | ".join(values) +
                             f" | {number(row['saving_vs_none_pct'], 2, True)} | "
                             f"{number(row['saving_vs_Am_pct'], 2, True)} | {row['status']} | {row['check']} |")
            lines += ["", "### Вклад групп", "",
                      "| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |",
                      "|---|---:|---:|---:|---:|"]
            for i, title in enumerate(TITLES, 1):
                e = effects[graph, mode, str(i)]
                lines.append(f"| {i}. {title} | {number(e['alone_saving_pct'], 2, True)} | "
                             f"{number(e['full_saving_pct'], 2, True)} | "
                             f"{number(e['mean_saving_s'], 9, True)} | {e['valid_pairs']} |")
        (folder / f"{graph}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (folder / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")

def render(folder, letters, base, pdf=True):
    meta, graphs, effects, savings = load(folder)
    write_report(folder, letters, base, meta, graphs, effects, savings, pdf)


def write_report(folder, letters, base, meta, graphs, effects, savings, pdf=True):
    markdown(folder / "markdown", graphs, effects, savings, letters, base)
    if not pdf:
        print(folder / "markdown/README.md", flush=True)
        return
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas

    path = folder / "comparison.pdf"
    tmp = path.with_suffix(".pdf.tmp")
    doc = Canvas(str(tmp), pagesize=A4)
    doc.setTitle("CFRA | Влияние групп оптимизаций GPU")
    width, height = A4
    dark, muted, teal, red = "#112E45", "#486277", "#006D63", "#A63624"
    white, pale, aqua = "#FFFFFF", "#F1F5F8", "#DDF3EA"
    left, right = 28, width - 28
    overview = [meta["tasks"][i:i+22] for i in range(0, len(meta["tasks"]), 22)]
    total = len(overview) + len(graphs)

    def text(x, top, value, size=9, color=dark, bold=False, align=False, limit=500):
        font = "Bold" if bold else "Body"
        value = str(value)
        size *= min(1, limit / max(1, stringWidth(value, font, size)))
        doc.setFillColor(HexColor(color))
        doc.setFont(font, size)
        (doc.drawRightString if align else doc.drawString)(x, height - top, value)

    def rect(y, h, color):
        doc.setFillColor(HexColor(color))
        doc.rect(left, height-y-h, right-left, h, stroke=0, fill=1)

    def start(index, title, section, subtitle):
        dest = "page" + str(index)
        doc.bookmarkPage(dest)
        doc.addOutlineEntry(title, dest)
        text(left, 31, "CFRA    /    GPU    /    FLPQ 6.0.0", 8.5, teal, True)
        text(right, 31, section, 8.5, muted, True, True)
        text(left, 62, title, 21, dark, True, limit=right-left)
        text(left, 81, subtitle, 9.2, muted, limit=right-left)
        rect(803, 0.6, "#B8CAD4")
        text(left, 820, "CFG_bench   /   CFRA incremental   /   SolverTime", 8, muted)
        text(right, 820, f"{index}  /  {total}", 8, muted, True, True)

    def header(y, columns):
        rect(y, 20, dark)
        for x, name, align in columns:
            text(x, y+13.5, name, 8.2, white, True, align)

    def change(x, y, value):
        color = muted if not value else teal if float(value) >= 0 else red
        text(x, y, number(value, 2, True), 8.2, color, False, True, 62)

    def timing(x, y, row, digits=6):
        result = number(row["mean_s"], digits) if row else "-"
        failed = row and not row["mean_s"]
        text(x, y, "сбой" if failed else result, 8.4, red if failed else dark, False, True, 65)

    hw = meta["hardware"]
    for page, section in enumerate(overview, 1):
        start(page, "Вклад оптимизаций GPU", "ОБЗОР",
              f"Графов {len(graphs)}   /   Задач {len(meta['tasks'])}   /   33 режима на задачу   /   5 повторов на режим")
        text(left, 105, "   /   ".join(hw.get("gpu") or []) + "   /   " + hw["cpu"], 8.6, muted, limit=right-left)
        header(121, [(35, "Группа", False), (205, "Флаги планировщика", False)])
        for i, flags in enumerate(meta["groups"]):
            y = 141 + 21*i
            if i % 2 == 0:
                rect(y, 21, pale)
            text(35, y+14, f"{i+1}   {TITLES[i]}", 8.6, dark, True)
            text(205, y+14, ", ".join(flags), 9, teal)
        text(left, 271, "Сравнение режимов", 14, dark, True)
        text(left, 290, "Среднее время решателя за пять запусков, с. Минимум выбран среди режимов с точными парами.", 8.9, muted)
        header(303, [(35, "Граф", False), (163, "Грамматика", False), (276, "Из 33", True),
                     (343, "Без опций, с", True), (402, "-Am, с", True), (476, "Все группы, с", True), (559, "Мин., с / №", True)])
        for i, task in enumerate(section):
            graph, mode = task["graph"], task["mode"]
            data = graphs[graph][mode]
            valid = [k for k in IDS if data[k]["mean_s"]]
            y = 323 + 17*i
            if i % 2 == 0:
                rect(y, 17, pale)
            text(35, y+11.5, graph, 8.4, dark, True, limit=120)
            text(163, y+11.5, MODES[mode], 8.4, muted)
            text(276, y+11.5, len(valid), 8.4, teal if len(valid)==33 else red, True, True)
            for x, key in ((343, "0"), (402, "Am"), (476, "31")):
                timing(x, y+11.5, data[key])
            best = min(valid, key=lambda k: float(data[k]["mean_s"])) if valid else None
            value = f"{number(data[best]['mean_s'])} / {label(best)}" if best else "-"
            text(559, y+11.5, value, 8.4, teal, True, True, 76)
        y = 349+17*len(section)
        text(left, y, "Как читать таблицы", 11.5, dark, True)
        for i, line in enumerate([
                "0 отключает опции планировщика. Режим 31 включает все 17 опций. -Am включает 12 базовых и middle.",
                "Положительная экономия означает сокращение времени. Малые различия могут быть следствием разброса.",
                "Прочерк означает отсутствие сравнения. При сбое замера или сверки координат среднее не приводится.",
                "На следующих страницах приведены все варианты. Подробные повторы и флаги сохранены в Markdown."]):
            text(left, y+18+14*i, line, 8.7, muted, limit=right-left)
        if len(meta["tasks"]) <= 4:
            y += 98
            text(left, y, "Вклад каждой группы по отдельности", 13, dark, True)
            text(left, y+17, "Экономия времени относительно режима 0, %. Слева от нуля показано замедление.", 8.8, muted)
            columns = [effects[t["graph"], t["mode"], str(i+1)]["alone_saving_pct"]
                       for t in section for i in range(len(TITLES))]
            scale = max([abs(float(v)) for v in columns if v] + [1])
            col = (right-166) / len(section)
            for j, t in enumerate(section):
                center = 166 + (j + 0.5)*col
                text(center-col/2+6, y+43, t["graph"], 9, dark, True, limit=col-12)
                text(center-col/2+6, y+56, MODES[t["mode"]], 8, muted)
                for i, title in enumerate(TITLES):
                    top = y+74+i*34
                    if j == 0:
                        text(left, top+4, title, 8.7, dark, True, limit=133)
                    value = effects[t["graph"], t["mode"], str(i+1)]["alone_saving_pct"]
                    length = (float(value) if value else 0) * (col/2-9) / scale
                    color = teal if length >= 0 else red
                    doc.setFillColor(HexColor("#EDF1F4"))
                    doc.rect(center-col/2+7, height-top, col-14, 6, stroke=0, fill=1)
                    doc.setFillColor(HexColor(color))
                    doc.rect(center+min(0, length), height-top, abs(length), 6, stroke=0, fill=1)
                    doc.setFillColor(HexColor(muted))
                    doc.rect(center-0.45, height-top-1, 0.9, 8, stroke=0, fill=1)
                    text(center-col/2+7, top+11, number(value, 2, True), 8, color, True)
            text(left, y+251, "На страницах графов дополнительно показан эффект той же группы в сочетании с другими.", 8.6, muted)
        doc.showPage()

    for page, (graph, modes) in enumerate(graphs.items(), len(overview)+1):
        first = next(iter(modes.values()))
        row = first["0"]
        start(page, graph, CATEGORIES.get(row["category"], row["category"]),
              f"Эталонных пар {int(row['expected']):,}".replace(",", " ") +
              "   /   Среднее время в секундах   /   Экономия при замене грамматики")
        header(96, [(35, "№", False), (71, "Группы", False), (151, "Короткие флаги", False),
                    (371, "Исходная, с", True), (475, "Переписанная, с", True), (559, "Экономия, %", True)])
        for i, key in enumerate(IDS):
            y = 116 + i*15.1
            if key == "Am" or i % 2 == 0:
                rect(y, 15.1, aqua if key == "Am" else pale)
            r = first[key]
            text(35, y+10.5, label(key), 8.3, teal, True)
            text(71, y+10.5, group_names(r), 8.3)
            text(151, y+10.5, "-" + "".join(letters[n] for n in r["options"].split(",")), 8.4, muted)
            for x, mode in ((371, "original"), (475, "rewritten")):
                timing(x, y+10.5, modes.get(mode, {}).get(key))
            change(559, y+10.5, savings.get((graph, key)))
        text(left, 640, "Средняя экономия при включении группы, с", 12, dark, True)
        text(left, 657, "В скобках указано число сопоставимых пар режимов из 16. Контроль -Am исключён.", 8.6, muted)
        header(668, [(35, "Группа", False), (393, "Исходная, с", True), (559, "Переписанная, с", True)])
        for i, title in enumerate(TITLES):
            y = 688 + i*18
            if i % 2 == 0:
                rect(y, 18, pale)
            text(35, y+12, f"{i+1}   {title}", 8.6)
            for x, mode in ((393, "original"), (559, "rewritten")):
                e = effects.get((graph, mode, str(i+1)))
                value = e and e["mean_saving_s"]
                desc = f"{number(value, 6, True)}  ({e['valid_pairs']})" if e else "-"
                color = muted if not value else teal if float(value) >= 0 else red
                text(x, y+12, desc, 8.6, color, True, True)
        text(left, 794, "Указаны разрешённые оптимизации. Конкретный путь вычислений зависит от правил и матриц.", 8, muted)
        doc.showPage()
    doc.save()
    tmp.replace(path)
    print(path, folder / "markdown/README.md", sep="\n", flush=True)

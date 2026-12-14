"""Reproduce the CPU and GPU comparison for a verified CFRA or cuBool revision.

Requires Python 3, ReportLab and Arial (Windows) or Liberation Sans (Linux).
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from statistics import median

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
# SHA256 prefix of the changed binary, experiment, date and immutable protocol revision.
REPORTS = {
    "f7b618ad": ("compact-indexed", "14 декабря 2026 года", "20900518940283d42adc5d30f9314f05a02cf216"),
    "9668cffd": ("product-rows", "14 декабря 2026 года", "8c3987fe1c98ee6b1ce51e4e9e6b0d3561d335f6"),
    "fddcf44d": ("product-output", "14 декабря 2026 года", "85a576616f14f58385d5956d393b2b79e5c7b892"),
    "ad37801b": ("row-cache-lazy", "12 декабря 2026 года", "08f584d276c8d1a958d58b4e7286a4b44b47243e"),
    "2865595c": ("merge-output", "14 декабря 2026 года", "b280dfa9152c211ff997ddf2eac04e3e5088396c"),
}
CATEGORY = {
    "Биология (UniProt)": ("unigraph_1", "unigraph_3"),
    "Анализ алиасов C": ("apache", "arch"),
    "Потоки данных": ("leela", "xz"),
    "Происхождение данных": ("airflow", "django"),
    "Алиасы с учётом полей": ("nab_field_sensitive_alias", "xz_field_sensitive_alias"),
    "Java points-to": ("avrora", "luindex"),
    "Разрешение имён": ("jiaozi", "jsonpath"),
    "RDF": ("atom", "generations"),
}
NAVY, SLATE, TEAL = "#142940", "#344358", "#007b60"
HEIGHT = A4[1]


def fmt(x, digits=3):
    return f"{x:.{digits}f}".replace(".", ",")


def integer(x):
    return f"{x:,}".replace(",", " ")


def load(name):
    lines = (HERE / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def wall(rows, variant):
    return median(r["variants"][variant]["wall_seconds"] for r in rows)


def compact_measurements(tag, version):
    subprocess.run([sys.executable, "-X", "utf8", HERE / "verify-compact-indexed.py"],
                   stdout=subprocess.DEVNULL, check=True)
    hashes = [s.split()[0] for s in (HERE / f"{tag}-installed.sha256").read_text().splitlines()]
    if not hashes[0].startswith(version):
        raise ValueError("Unexpected CFRA executable")
    exact = {r["graph"]: r["reference"]["pairs"] for r in load(f"{tag}-exact")}
    pairs = [r for r in load(f"{tag}-smallcpu") if r["phase"] == "measure"]
    gpu = [r for stage in ("paired", "control", "confirm") for r in load(f"{tag}-{stage}")]
    table, before, after = {}, 0, 0
    for category, graphs in CATEGORY.items():
        for g in graphs:
            rows = [r for r in pairs if r["graph"] == g]
            trials = [r for r in gpu if r["graph"] == g]
            if len(trials) != 6 or len(rows) != (0 if g == "apache" else 2):
                raise ValueError(g)
            before += wall(trials, "baseline")
            after += wall(trials, "candidate")
            a, b = (wall(rows, "cpu"), wall(rows, "gpu")) if rows else (None, wall(trials, "candidate"))
            table[g] = (category, g, integer(exact[g]), a, b)
    profiles = load(f"{tag}-profile") + load(f"{tag}-extended")
    calls = [sum(r["variants"][side]["memory_and_sync_api"]["cudaStreamSynchronize_v3020"]["calls"]
                 for r in profiles) for side in ("baseline", "candidate")]
    return table, before, after, calls, hashes


def measurements(tag, version):
    if tag == "compact-indexed":
        return compact_measurements(tag, version)
    # Keep the original checks for hashes, execution order, pairs and profiles.
    check = {"merge-output": ["verify-merge-output.py"],
             "product-rows": ["verify-merge-output.py", "--rows"],
             "product-output": ["verify-merge-output.py", "--product"],
             "row-cache-lazy": ["verify-row-cache.py", "--lazy"]}[tag]
    for command in (check,
                    ["summarize-fastmatrix.py", f"fastmatrix-{tag}"]):
        subprocess.run([sys.executable, "-X", "utf8", *command], cwd=HERE,
                       stdout=subprocess.DEVNULL, check=True)

    manifest = json.loads((HERE / f"fastmatrix-{tag}-builds.json").read_text())
    hashes = [line.split()[0] for line in (HERE / f"{tag}-installed.sha256").read_text().splitlines()]
    if (hashes[0] != manifest["gpu"] or hashes[1] not in manifest["libraries"].values()
            or not hashes[1].startswith(version) or manifest["repeats"] != 2):
        raise ValueError("Unexpected CFRA build or sample size")

    exact = {r["graph"]: r["reference"] for r in load(f"{tag}-exact")}
    cpu = {r["graph"]: r for r in load(f"fastmatrix-{tag}-exact")}
    paired = [r for r in load(f"fastmatrix-{tag}-paired") if r["phase"] == "measure"]
    gpu = [r for stage in ("paired", "control", "confirm") for r in load(f"{tag}-" + stage)]
    table, before, after = {}, 0, 0
    for category, graphs in CATEGORY.items():
        for g in graphs:
            ref = exact[g]
            rows = [r for r in paired if r["graph"] == g]
            trials = [r for r in gpu if r["graph"] == g]
            if len(trials) != 6:
                raise ValueError(g)
            before += wall(trials, "baseline")
            after += wall(trials, "candidate")
            if g == "apache":
                # Only this row uses the six GPU trials. Exclude it from paired totals.
                if rows or g in cpu:
                    raise ValueError("Check apache inclusion")
                a, b = None, wall(trials, "candidate")
            else:
                if (len(rows) != 2 or not all(v["ok"] for r in rows for v in r["variants"].values())
                        or cpu[g]["status"] != "exact" or cpu[g]["pairs"] != ref["pairs"]
                        or cpu[g]["reference_sha256"] != ref["answer_sha256"]):
                    raise ValueError(g)
                a, b = wall(rows, "cpu"), wall(rows, "gpu")
            table[g] = (category, g, integer(ref["pairs"]), a, b)
    if tag not in ("product-output", "product-rows") and {g for _, g, _, a, b in table.values() if a and a > b} != {
            "unigraph_3", "arch", "jsonpath"}:
        raise ValueError("Update the analysis of CPU and GPU results")
    profiles = load(f"{tag}-api")
    api = "cudaStreamSynchronize_v3020" if tag != "row-cache-lazy" else "cudaMalloc_v3020"
    calls = [sum(r["variants"][side]["api"][api]["calls"] for r in profiles)
             for side in ("baseline", "candidate")]
    return table, before, after, calls, hashes


def fonts():
    windows = Path("C:/Windows/Fonts")
    linux = Path("/usr/share/fonts/truetype/liberation2")
    for name, win, alt in [("Body", "arial.ttf", "Regular"), ("Bold", "arialbd.ttf", "Bold")]:
        path = windows / win if (windows / win).exists() else linux / f"LiberationSans-{alt}.ttf"
        pdfmetrics.registerFont(TTFont(name, str(path)))


def draw(pdf, tag, date, protocol, table, before, after, calls, hashes):
    compact = tag == "compact-indexed"
    product = tag in ("product-output", "product-rows")

    def line(x, y, text, size=11, bold=False, ink=NAVY, right=False, limit=None):
        font = "Bold" if bold else "Body"
        width = pdfmetrics.stringWidth(text, font, size)
        if width > (limit or (x - 49 if right else 546 - x)) + 0.1:
            raise ValueError(f"Text exceeds available width: {text}")
        pdf.setFillColor(HexColor(ink))
        pdf.setFont(font, size)
        (pdf.drawRightString if right else pdf.drawString)(x, HEIGHT - y, text)

    def para(y, text, size=11, step=None):
        for part in simpleSplit(text, "Body", size, 495):
            line(50, y, part, size)
            y += step or size * 1.35
        return y

    def footer(page):
        if page > 1:
            link = "Протокол измерений и исходные данные"
            line(50, 770, link, 9.5, ink=TEAL)
            pdf.linkURL(protocol, (50, HEIGHT - 773, 50 + pdfmetrics.stringWidth(link, "Body", 9.5),
                                   HEIGHT - 759), relative=0, thickness=0)
            line(545, 770, f"CFRA {hashes[0][:8]}   /   cuBool {hashes[1][:8]}", 9.5, ink="#536879", right=True)
        line(50, HEIGHT - 30, f"FLPQ_Data 6.0.0   /   {date}", 9, ink="#536879")
        line(550, HEIGHT - 30, str(page), 9, right=True)
        pdf.showPage()

    def total(column, exclude=None):
        return sum(row[column] for g, row in table.items() if row[3] is not None and g != exclude)

    def ratio(graph):
        a, b = table[graph][-2:]
        return fmt(a / b, 2)

    def comparison_table(values):
        rows = [("Категория FLPQ", "Граф", "Эталон, пар", "CPU, с", "GPU, с")]
        missing = "-" if compact else "–"
        rows.extend((c, g, n, fmt(a) if a is not None else missing, fmt(b) if b is not None else missing)
                    for c, g, n, a, b in values)
        for i, row in enumerate(rows):
            top = 140.9 + i * 22
            pdf.setFillColor(HexColor(NAVY if not i else ("#edf3f7" if i % 2 else "#ffffff")))
            pdf.rect(50, HEIGHT - top - 22, 495, 22, stroke=0, fill=1)
            for j, (x, width) in enumerate(zip((56, 193, 339, 469, 539), (128, 139, 72, 48, 62))):
                line(x, top + 14, row[j], 9, not i, "#ffffff" if not i else "#000000", j > 2, width)

    line(50, 73, "Сравнение CPU и GPU на графах FLPQ", 21, True)
    if compact:
        y = para(99.35, "Восемь категорий FLPQ, по два графа в каждой. На CPU запущен FastMatrix "
                 f"(CFL_adv -t -efbl), на GPU запущена CFRA {hashes[0][:8]} в режиме incremental с cuBool "
                 f"{hashes[1][:8]}. В таблице приведены медианы полного времени запуска в секундах.")
    else:
        y = para(99.35, "Восемь категорий FLPQ, по два графа в каждой. На CPU запущен FastMatrix "
                 f"(CFL_adv -t -efbl), на GPU — CFRA incremental с cuBool {hashes[1][:8]}. В таблице приведены "
                 "медианы полного времени запуска в секундах.")
    if y > 145:
        raise ValueError("Introduction is too long")
    comparison_table(table.values())

    a, b = total(3), total(4)
    line(50, 538, f"Сумма медиан по 15 графам составила {fmt(a)} с на CPU и {fmt(b)} с на GPU.", 11, True)
    if product or compact:
        wins = [g for _, g, _, cpu, gpu in table.values() if cpu and cpu > gpu]
        direction = "меньше" if b < a else "больше"
        y = para(557, f"В сумме GPU потратил на {fmt(100 * abs(1 - b / a), 2)}% {direction} времени. "
                 f"GPU выиграл на {len(wins)} из 15 графов ({', '.join(wins)}). "
                 f"На остальных {15 - len(wins)} графах быстрее CPU.", 10, 13.8)
    else:
        y = para(557, f"В сумме GPU потратил на {fmt(100 * (1 - b / a), 2)}% меньше времени. Он оказался быстрее "
                 "на трёх графах — unigraph_3, arch и jsonpath. На остальных 12 графах быстрее CPU.", 10, 13.8)
    y = para(y + 9, "Для каждого из 15 графов обе программы запустили по одному разу для прогрева и по два раза "
             "для измерения. Порядок запуска чередовали. Время включает чтение файлов, инициализацию, "
             "вычисления и завершение процесса. Суммы рассчитаны до округления.", 10, 13.8)
    component = "CFRA" if compact else "cuBool"
    y = para(y + 9, "Ранее на apache FastMatrix исчерпал лимит адресного пространства в "
             "6 400 МиБ. В этой серии FastMatrix на apache не запускали. Для GPU указана медиана шести запусков "
             f"без прогрева из отдельного сравнения версий {component}. В общую сумму apache не входит.", 10, 13.8)
    y = para(y + 9, "Эталон показывает, для скольких пар вершин существует путь, допустимый по грамматике. "
             "Координаты пар в ответах GPU совпали с эталоном FLPQ_Data на всех 16 графах. "
             "На 15 графах с парными замерами ответы CPU и GPU совпали по всем координатам.", 10, 13.8)
    y = para(y + 17, "Intel Core i7-11370H, 16 ГБ ОЗУ, NVIDIA GeForce RTX 3060 Laptop (6 ГиБ). WSL2, CUDA 12.4.", 10)
    if y > 782:
        raise ValueError("Page one overflow")
    footer(1)

    line(50, 73, "Почему результаты различаются", 21, True)
    description = ("На диаграмме показаны шесть примеров из таблицы. " if product or compact else
                   "На диаграмме показаны все три графа, где выиграл GPU, и три примера, где быстрее CPU. ")
    para(99.35, description + "Чем левее точка, тем меньше времени занял запуск программы.")
    line(64, 151, "Полное время запуска CFPQ", 15.5, True)
    line(64, 168, "Медианы двух измерений в секундах, логарифмическая шкала", 9.4)

    def xpos(t):
        return 222 + 107.5 * math.log10(t / 0.1)

    for t in (0.1, 0.3, 1, 3, 10, 30):
        x = xpos(t)
        label = str(t).replace(".", ",")
        pdf.setStrokeColor(HexColor("#c9d8e6"))
        pdf.setLineWidth(0.6)
        pdf.line(x, HEIGHT - 177, x, HEIGHT - 405)
        line(x - pdfmetrics.stringWidth(label, "Body", 9) / 2, 417, label, 9)
    for i, g in enumerate(("unigraph_3", "arch", "jsonpath", "django", "luindex", "avrora")):
        y = 187 + 38 * i
        line(64, y + 9, g, 10.7, True, limit=65)
        for label, t, color in zip(("CPU · CFL_adv", "GPU · CFRA"), table[g][-2:], (SLATE, TEAL)):
            line(140, y + 3.1, label, 9.3, ink=color, limit=77)
            x = xpos(t)
            pdf.setFillColor(HexColor(color))
            pdf.circle(x, HEIGHT - y, 2.7, fill=1, stroke=0)
            if product or compact:
                pdf.setFillColor(HexColor("#ffffff"))
                pdf.rect(x + 4, HEIGHT - y - 5, pdfmetrics.stringWidth(fmt(t), "Body", 9.2) + 3,
                         10, stroke=0, fill=1)
            line(x + 5.6, y + 3.1, fmt(t), 9.2, ink=color)
            y += 13.4

    line(50, 451, "Как один граф влияет на общий результат", 13, True)
    a, b = total(3, "unigraph_3"), total(4, "unigraph_3")
    if compact:
        cpu, gpu = table["unigraph_3"][-2:]
        y = para(473, f"На unigraph_3 GPU сэкономил {fmt(cpu - gpu)} с. Даже без этого графа "
                 f"сумма медиан на остальных 14 задачах составила {fmt(a)} с на CPU и {fmt(b)} с на GPU. "
                 "Экономия на крупных задачах перевесила отставание на коротких.")
    elif product:
        cpu, gpu = table["unigraph_3"][-2:]
        direction = "меньше" if b < a else "больше"
        y = para(473, f"На unigraph_3 время сократилось с {fmt(cpu)} с на CPU до {fmt(gpu)} с на GPU. "
                 f"Экономия на этом графе составила {fmt(cpu - gpu)} с. "
                 f"Без него на 14 графах CPU потратил {fmt(a)} с, а GPU — {fmt(b)} с. "
                 f"На этих задачах GPU затратил на {fmt(100 * abs(b / a - 1), 2)}% {direction} времени, чем CPU.")
    else:
        y = para(473, f"На unigraph_3 GPU быстрее CPU в {ratio('unigraph_3')} раза, на arch — в {ratio('arch')} раза, "
                 f"на jsonpath — в {ratio('jsonpath')} раза. Без unigraph_3 на оставшихся 14 графах сумма медиан "
                 f"составляет {fmt(a)} с на CPU и {fmt(b)} с на GPU. В этом случае GPU тратит на "
                 f"{fmt(100 * (b / a - 1), 2)}% больше времени.")
    line(50, y + 15, f"Что изменилось в {component}", 13, True)
    if compact:
        previous = json.loads((HERE / f"{tag}-paired-builds.json").read_text())["variants"]["baseline"]
        if previous["library_sha256"] != hashes[1]:
            raise ValueError("cuBool changed between CFRA versions")
        previous = previous["binary_sha256"][:8]
        y = para(y + 37, "Для произведения трёх матриц с постоянными крайними матрицами CFRA может "
                 "пропустить построение промежуточного результата. GPU проверяет новые пары в средней "
                 "матрице. CPU отбирает совпадения для следующей итерации.")
        y = para(y + 5, f"На 17 графах с учётом gson число вызовов cudaStreamSynchronize снизилось "
                 f"с {integer(calls[0])} до {integer(calls[1])}. Библиотека cuBool осталась прежней.", 10, 13.6)
    elif product:
        if tag == "product-rows":
            previous = "fddcf44d"
            y = para(y + 37, "Перед умножением матриц cuBool обнуляет счётчики длин строк. Теперь CPU "
                     "может сразу отправить следующую команду. Поток CUDA сохраняет порядок операций, "
                     "поэтому GPU закончит запись нулей до чтения счётчиков.")
        else:
            previous = "2865595c"
            y = para(y + 37, "При булевом умножении матриц cuBool заранее вычисляет длины строк. "
                     "Ядра CUDA записывают номера столбцов сразу на свои места. Теперь библиотека "
                     "пропускает предварительное заполнение выходного массива и ожидание этой операции.")
        y = para(y + 5, f"На 17 графах, включая gson, число ожиданий потока снизилось с {integer(calls[0])} "
                 f"до {integer(calls[1])}. Пик выделенной видеопамяти не изменился ни на одном графе.", 10, 13.6)
    elif tag == "merge-output":
        previous = "ad37801b"
        y = para(y + 37, "При слиянии двух матриц с суммарным числом элементов до 8 192 ядра CUDA "
                 "сразу записывают длины строк и номера столбцов. Раньше перед каждой из этих операций "
                 "Thrust заполнял массив нулями и ждал завершения записи.")
        y = para(y + 5, f"В 17 профилях, включая gson, число ожиданий потока снизилось с {integer(calls[0])} "
                 f"до {integer(calls[1])}. Пик выделенной видеопамяти не изменился ни на одном графе.", 10, 13.6)
    else:
        previous = "9dc812e0"
        y = para(y + 37, "cuBool хранит до 16 свободных блоков видеопамяти общим объёмом до 1 МиБ. "
                 "При запросе того же размера она может выдать готовый блок. Событие CUDA для синхронизации "
                 "создаётся при первом повторном использовании памяти.")
        y = para(y + 5, f"На 17 графах, включая gson, число вызовов cudaMalloc и cudaFree снизилось "
                 f"со {integer(calls[0])} до {integer(calls[1])} для каждой функции. "
                 "Число явных синхронизаций осталось прежним.", 10, 13.6)
    line(50, y + 15, f"Сравнение двух версий {component} на GPU", 13, True)
    y = para(y + 37, "На каждом из 16 графов в отдельной серии провели по шесть парных запусков без прогрева. "
             f"Сумма медиан полного времени составила {fmt(before)} с для {previous} и "
             f"{fmt(after)} с для {hashes[0 if compact else 1][:8]}. Экономия составила {fmt(100 * (1 - after / before), 2)}%.")
    y = para(y + 7, "Проверка координат и профилирование в замеры "
             "времени не входят. Дополнительный граф gson исключён из обеих сумм.", 9.5, 12.7)
    if y > 758:
        raise ValueError(f"Page two overflow: {y}")
    footer(2)

    if not compact:
        return

    # Keep these independent samples out of both catalog totals.
    large = ("tradebeans", "tradesoap", "jython")
    extra = []
    for g in (*large, "gson"):
        series = "smallcpu" if g == "gson" else "cpu"
        runs = [r for r in load(f"{tag}-{series}") if r["graph"] == g and r["phase"] == "measure"]
        if len(runs) != 2:
            raise ValueError(g)
        extra.append(("Java points-to", g, integer(runs[0]["expected"]), wall(runs, "cpu"), wall(runs, "gpu")))
    outside = {r["graph"]: r for r in load(f"{tag}-outside")}
    if (not outside["jackson"]["gpu"]["reference_match"]
            or not outside["shattered_pixel_dungeon"]["gpu"]["timeout"]
            or "cuBool error 4" not in outside["libgdx"]["gpu"]["error"]
            or outside["libgdx"]["expected"] is not None):
        raise ValueError("Update the description of the resource limits")
    for g in ("jackson", "shattered_pixel_dungeon", "libgdx"):
        run = outside[g]["gpu"]
        category = "Java points-to" if g == "jackson" else "Разрешение имён"
        count = outside[g]["expected"]
        extra.append((category, g, integer(count) if count is not None else "-", None,
                      run["wall_seconds"] if run["completed"] else None))

    line(50, 73, "Дополнительные графы FLPQ", 21, True)
    y = para(99.35, "Эти семь графов не входят в суммы на первых двух страницах. Для первых четырёх "
             "указаны медианы двух замеров после прогрева. Для jackson приведено время одного "
             "запуска GPU без прогрева. Прочерк означает, что измерения или эталона нет.")
    if y > 145:
        raise ValueError("Appendix introduction is too long")
    comparison_table(extra)
    a, b = [sum(row[j] for row in extra if row[1] in large) for j in (3, 4)]
    line(50, 349, "Три крупных графа Java points-to", 13, True)
    y = para(371, f"На tradebeans, tradesoap и jython сумма медиан составила {fmt(a)} с на CPU "
             f"и {fmt(b)} с на GPU. На этих трёх задачах GPU справился в {fmt(a/b, 2)} раза быстрее. "
             "У обеих реализаций все пары совпали с эталоном FLPQ.")
    y = para(y + 6, "Граф gson измеряли вместе с основным каталогом как дополнительный пример. "
             "Его результаты приведены отдельно и не входят в сумму по трём крупным графам.", 10, 13.8)
    sizes = {r["graph"]: r["vertices"] for r in load(f"{tag}-large")}
    peaks = {r["graph"]: r["profile"]["peak_tracked_cuda_bytes"] for r in load(f"{tag}-largeprofile")}
    offsets = {r["graph"]: r["input_offsets_bytes"] for r in load("large-java-name-verify-main")}
    line(50, y + 16, "Почему теперь хватает видеопамяти", 13, True)
    y = para(y + 38, f"В tradebeans {integer(sizes['tradebeans'])} вершины, в tradesoap "
             f"{integer(sizes['tradesoap'])} вершин. Прежде CFRA создавала отдельную матрицу для каждой метки. "
             f"Только для смещений строк потребовалось бы {fmt(offsets['tradebeans']/2**30, 2)} и "
             f"{fmt(offsets['tradesoap']/2**30, 2)} ГиБ соответственно. Прежняя версия прерывалась при загрузке.")
    y = para(y + 6, f"В новой версии пик выделений CUDA за всё решение составил "
             f"{integer(round(peaks['tradebeans']/2**20))} МиБ на tradebeans и "
             f"{integer(round(peaks['tradesoap']/2**20))} МиБ на tradesoap. Профилировщик учитывал "
             "выделения программы без затрат драйвера и рабочего стола.", 10, 13.8)
    line(50, y + 16, "Где пока нет парного сравнения", 13, True)
    y = para(y + 38, "На jackson GPU впервые получил полный ответ. Все координаты проверены. "
             "Ранее FastMatrix исчерпал память на трёх последних графах. В этой серии на них "
             "запускали только CFRA.", 10.5, 14.4)
    y = para(y + 6, f"На shattered_pixel_dungeon ({integer(outside['shattered_pixel_dungeon']['vertices'])} вершин) "
             "расчёт не завершился за 300 с. На libgdx "
             f"({integer(outside['libgdx']['vertices'])} вершины) при построении входной матрицы cuBool "
             "вернула ошибку памяти с кодом 4. Время до остановки не учитывалось.", 10.5, 14.4)
    if y > 758:
        raise ValueError(f"Appendix overflow: {y}")
    footer(3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", choices=REPORTS, default="f7b618ad")
    version = parser.parse_args().version
    tag, date, revision = REPORTS[version]
    protocol = (f"https://github.com/alken1t15/cfpq-gpu-research/blob/{revision}/"
                f"experiments/2026-12-11-cfra-architecture/{tag}.md")
    output = HERE.parents[1] / f"output/pdf/cfpq-flpq-comparison-{version}.pdf"
    data = measurements(tag, version)
    fonts()
    output.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(output), pagesize=A4, pageCompression=1, invariant=1)
    component = "CFRA" if tag == "compact-indexed" else "cuBool"
    pdf.setTitle(f"Сравнение CPU и GPU на графах FLPQ | {component} {version}")
    pdf.setAuthor("CFRA")
    pdf.setSubject(f"FastMatrix и CFRA incremental на 16 графах FLPQ_Data 6.0.0, {date}")
    draw(pdf, tag, date, protocol, *data)
    pdf.save()
    print(output)


if __name__ == "__main__":
    main()

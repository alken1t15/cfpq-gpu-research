"""Render the two catalog tables and active CUDA memory observations."""
from pathlib import Path
import csv
import importlib.util
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "output/pdf/cfpq-gpu-shared-middle.pdf"
spec = importlib.util.spec_from_file_location("block_table", HERE.parent / "2026-12-26-block-catalog/report.py")
style = importlib.util.module_from_spec(spec)
spec.loader.exec_module(style)
label, band, values, fmt = style.label, style.band, style.values, style.fmt


def page(n, title, note):
    label(30, 807, "CFRA   /   FLPQ     +     CUDA", 9, True, style.GREEN)
    label(565, 807, "26.12.2026    /    RTX 3060 Laptop   6 ГиБ", 9, False, style.MUTED, True)
    label(30, 774, title, 21, True)
    label(30, 754, note, 10, False, style.MUTED)
    band(47, 0.6, "#B3C5CC")
    label(30, 31, "CFG_bench   /   incremental   /   среднее пяти измерений SolverTime", 8.5, False, style.MUTED)
    label(565, 31, f"{n}   /   3", 9, True, style.GREEN, True)


def table(rows, step):
    y = 723
    band(y-5, 19, style.NAVY)
    for x, name in [(35, "Категория FLPQ"), (148, "Граф"), (339, "Эталон, пар"),
                    (414, "База, с"), (487, "С middle, с"), (559, "Изменение")]:
        label(x, y+1, name, 8.6, True, "#FFFFFF", x > 300)
    prev, a, b = "", 0., 0.
    for i, row in enumerate(rows):
        y -= step
        cat = style.CATS[row["category"]]
        if i % 2 == 0:
            band(y-4.8, step, "#F1F6F7")
        if prev != cat:
            label(35, y, cat, 8.6, True, limit=110)
        prev = cat
        label(148, y, row["graph"], 8.7, limit=119)
        label(339, y, f"{int(row['pairs']):,}".replace(",", " "), 8.7, False, style.MUTED, True, 67)
        if row["standard_check"] == "memory_error":
            label(414, y, "Сбой памяти", 8.5, True, style.RUST, True)
            label(487, y, fmt(row["middle_s"]), 9, False, style.NAVY, True)
            label(559, y, "-", 9, False, style.MUTED, True)
            continue
        a += float(row["standard_s"])
        b += float(row["middle_s"])
        values(y, row["standard_s"], row["middle_s"], float(row["change_pct"]))
    y -= 20
    band(y-6, 20, "#DFEEEB")
    label(35, y, "Сумма средних по задачам с двумя точными ответами", 9, True)
    values(y, a, b, 100*(b/a-1), True)


def memory(rows):
    y = 432
    label(30, 465, "Занятая видеопамять при проверке Java points-to", 14, True)
    band(y-5, 19, style.NAVY)
    for x, title in [(35, "Граф"), (207, "База, МиБ"), (320, "С middle, МиБ"),
                     (431, "Входных матриц"), (559, "Координат в плане")]:
        label(x, y+1, title, 8.8, True, "#FFFFFF", x > 100)
    for i, r in enumerate(rows):
        y -= 18
        if i % 2 == 0:
            band(y-5, 18, "#F1F6F7")
        label(35, y, r["graph"])
        for x, k in [(207, "standard_mib"), (320, "middle_mib"), (431, "inputs"), (559, "probes")]:
            val = r[k]
            label(x, y, (fmt(val, 1) if "mib" in k else f"{int(val):,}".replace(",", " ")) if val else "-",
                  9, False, style.NAVY, True)


def comparison():
    with (HERE / "comparison/summary.csv").open(newline="") as src:
        rows = list(csv.DictReader(src))
    if len(rows) != 8 or any(r["mode"] != "rewritten" or r["cpu_pairs"] != "exact"
                             or r["gpu_pairs"] != "exact" for r in rows):
        raise ValueError("Check CPU/GPU exports")
    page(3, "FastMatrix и CFRA на Java points-to", "Переписанная грамматика  /  8 графов  /  5 парных раундов на каждом графе")
    y = 714
    band(y-7, 23, style.NAVY)
    for x, name in [(36, "Граф"), (245, "Эталон, пар"), (351, "CPU, с"), (449, "GPU, с"), (558, "Быстрее")]:
        label(x, y, name, 10, True, "#FFFFFF", x > 100)
    a = b = 0.
    for i, row in enumerate(sorted(rows, key=lambda r: r["graph"])):
        y -= 28
        if i % 2 == 0:
            band(y-8, 28, "#F1F6F7")
        x, z = float(row["cpu_mean_s"]), float(row["gpu_mean_s"])
        a += x
        b += z
        label(36, y, row["graph"], 10, True)
        label(245, y, f"{int(row['expected']):,}".replace(",", " "), 10, False, style.MUTED, True)
        for right, val in [(351, x), (449, z)]:
            label(right, y, fmt(val), 10, val == min(x, z), style.NAVY, True)
        label(558, y, "GPU" if z < x else "CPU", 10, True, style.GREEN, True)
    y -= 32
    band(y-9, 29, "#DFEEEB")
    label(36, y, "Сумма средних", 10, True)
    label(351, y, fmt(a), 10, True, style.NAVY, True)
    label(449, y, fmt(b), 10, True, style.NAVY, True)
    label(558, y, "GPU" if b < a else "CPU", 10, True, style.GREEN, True)
    label(30, 401, "Время решателя по графам, с", 14, True)
    colors = ("#315C7D", "#008171")
    for x, name, color in zip((440, 503), ("CPU", "GPU"), colors):
        label(x, 401, name, 10, True, color)
    maximum = max(float(r[k + "_mean_s"]) for r in rows for k in ("cpu", "gpu"))
    for i, r in enumerate(sorted(rows, key=lambda r: -max(float(r["cpu_mean_s"]), float(r["gpu_mean_s"])))):
        y = 369 - i*30
        label(30, y, r["graph"], 9)
        for j, k in enumerate(("cpu", "gpu")):
            style.pdf.setFillColor(style.HexColor(colors[j]))
            style.pdf.rect(128, y+5-10*j, float(r[k + "_mean_s"]) * 426 / maximum, 7, fill=1, stroke=0)
    label(30, 111, "На Intel Core i7-11370H запущен FastMatrix (CFL_adv -efbl), 4 потока OpenMP.", 9.5, False, style.MUTED)
    label(30, 95, "На RTX 3060 Laptop запущена CFRA (incremental, all,middle). В обоих режимах пары точны.", 9.5, False, style.MUTED)
    label(30, 79, "Это отдельная серия. Время GPU может отличаться от замеров при сравнении двух режимов CFRA.", 9.5, False, style.MUTED)


def main():
    for root, fonts in [("C:/Windows/Fonts", ["arial", "arialbd"]),
                        ("/usr/share/fonts/truetype/liberation2", ["LiberationSans-Regular", "LiberationSans-Bold"])]:
        if (Path(root) / (fonts[0] + ".ttf")).exists():
            for face, filename in zip(("Body", "Strong"), fonts):
                pdfmetrics.registerFont(TTFont(face, str(Path(root) / (filename + ".ttf"))))
            break
    else:
        raise RuntimeError("Install Arial or Liberation Sans")
    with (HERE / "catalog.csv").open(newline="") as src:
        data = list(csv.DictReader(src))
    original, rewritten = (style.group([r for r in data if r["mode"] == mode])
                           for mode in ("original", "rewritten"))
    java = [r for r in rewritten if r["category"] == "java_points_to"]
    paired = [r for r in java if r["standard_s"]]
    if (len(original), len(rewritten), len(paired)) != (40, 10, 5) or any(r["middle_check"] != "exact" for r in data):
        raise ValueError("Check coverage")
    a, b = [sum(float(r[k + "_s"]) for r in paired) for k in ("standard", "middle")]
    OUT.parent.mkdir(exist_ok=True, parents=True)
    pdf = style.pdf = Canvas(str(OUT), pagesize=A4, invariant=1)
    pdf.setTitle("CFRA на GPU. Повторное использование общего произведения")
    page(1, "Общее произведение на GPU", "Переписанные грамматики Муравьёва из FLPQ   /   10 задач   /   2 категории")
    table(rewritten, 19)
    memory(java)
    for i, line in enumerate([
        "Память измерена на всей видеокарте при отдельной проверке пар с интервалом около 5 мс.",
        "Последние два столбца показывают количество загруженных матриц CSR и число координат",
        "в плане проверки на GPU. Прочерк означает отсутствие данных из-за сбоя базового режима.",
    ]):
        label(30, 259 - i*14, line, 9.5, False, style.MUTED)
    band(81, 115, "#DFEEEB")
    label(40, 175, "Java points-to", 12, True, style.GREEN)
    label(40, 154, f"На пяти сопоставимых задачах сумма средних снизилась с {fmt(a,3)} до {fmt(b,3)} с.", 10)
    label(40, 136, f"Ускорение по сумме составило {fmt(a/b,2)} раза. Во всех 25 раундах middle был быстрее.", 10)
    label(40, 114, "На jackson, tradebeans и tradesoap новый режим дал точные ответы. Для этих трёх графов", 10)
    label(40, 99, "у базового режима нет времени, поэтому они исключены из расчёта ускорения.", 10)
    pdf.showPage()
    page(2, "Исходные грамматики", "40 графов FLPQ   /   все ответы совпали с эталоном в обоих режимах")
    table(original, 15.1)
    label(30, 74, "База использует 12 штатных оптимизаций. Режим all,middle дополнительно ищет общие произведения.", 9)
    label(30, 60, "На этих 40 задачах преобразование не применялось. Отрицательный процент означает снижение времени.", 9)
    pdf.showPage()
    comparison()
    pdf.save()
    print(OUT)


if __name__ == "__main__":
    main()

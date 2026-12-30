"""Rebuild the annotated tables with Pillow and the DejaVu Sans fonts."""
from collections import defaultdict
from functools import lru_cache
from math import log2, log10
from statistics import median

from PIL import Image, ImageDraw, ImageFont

from verify import ROOT, load

PNG = ROOT / "analysis/png"
BLUE, GREEN, RED = (17, 74, 144), (0, 111, 77), (175, 40, 45)
INK, SLATE = "#14293e", "#425c73"
ERROR = {"memory_error": "MEM", "timeout": "OOT", "memory_error,timeout": "M/T"}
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


def fmt(x, digits=3):
    return f"{x:.{digits}f}".replace(".", ",")


def color(value, scale):
    if scale == "ratio":
        end = GREEN if value >= 1 else RED
        strength = (abs(log2(value)) / 6) ** 0.52
    else:
        lo, hi = 0.015, 250
        end, strength = BLUE, log2(value / lo) / log2(hi / lo)
    t = min(1, max(0, strength))
    return tuple(round(a + t * (b - a)) for a, b in zip((245, 248, 251), end))


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size * 2)


def table(name, title, caption, labels, widths, rows, boundaries=()):
    # Positions are logical pixels. Render at twice the display resolution for GitHub.
    left, top, height = 20, 118, 32
    width = sum(widths) + 2 * left
    im = Image.new("RGB", (width * 2, (top + height * len(rows) + 22) * 2), "white")
    draw = ImageDraw.Draw(im)

    def text(x, y, string, size, bold=False, ink=INK, anchor="lm", limit=0):
        face = font(size, bold)
        if limit and draw.textlength(string, font=face) > 2 * limit:
            raise ValueError(f"{name}: {string} exceeds column width")
        draw.text((2*x, 2*y), string, fill=ink, font=face, anchor=anchor)

    text(left, 26, title, 22, True, limit=width-40)
    text(left, 56, caption, 14, ink=SLATE, limit=width-40)
    x = left
    for j, (label, w) in enumerate(zip(labels, widths, strict=True)):
        text(x+8 if not j else x+w/2, 95, label, 14, True,
             anchor="lm" if not j else "mm", limit=w-10)
        x += w
    for i, row in enumerate(rows):
        x, y = left, top + i*height
        for j, (cell, w) in enumerate(zip(row, widths, strict=True)):
            bg = "#f3f6f9" if i % 2 == 0 else "#fafbfc"
            ink = INK
            if isinstance(cell, tuple):
                cell, value, scale = cell
                bg = color(value, scale)
                if sum(c*v for c, v in zip(bg, (0.21, 0.72, 0.07))) < 136:
                    ink = "white"
            elif cell in ("MEM", "OOT", "M/T", "—"):
                bg, ink = "#dfe4ea", SLATE
            draw.rectangle((2*x, 2*y, 2*(x+w)-3, 2*(y+height)-3), bg)
            text(x+8 if not j else x+w/2, y+height/2, cell, 14, j == len(row)-1,
                 ink, "lm" if not j else "mm", w-12)
            x += w
        if i in boundaries or not i:
            draw.line((2*left, 2*y-1, 2*x-2, 2*y-1), fill="#8397a7", width=2)
    im.save(PNG / (name + ".png"))


def block(graphs, cells, mode):
    tasks = [(r["graph"], mode) for r in graphs if (r["graph"], mode, "Am") in cells]
    categories = [cells[g, m, "Am"]["category"] for g, m in tasks]
    borders = [i for i in range(1, len(tasks)) if categories[i] != categories[i-1]]
    keys = ["0", "1", "2", "4", "8", "16", "31", "Am"]
    names = ["Без групп", "Г1", "Г2", "Г3", "Г4", "Г5", "Все пять", "-Am"]
    grammar = "Исходная грамматика" if mode == "original" else "Грамматика Муравьёва из FLPQ_Data"
    for metric, title, note in [
        ("seconds", "Время решателя, с", "Среднее пяти запусков. Чем темнее ячейка, тем больше время."),
        ("ratio", "Ускорение относительно режима без групп", "Зелёный цвет означает ускорение, красный — замедление."),
    ]:
        rows = []
        ratio = metric == "ratio"
        for g, m in tasks:
            base = cells[g, m, "0"].get("seconds")
            row = [g]
            for k in keys[int(ratio):]:
                r = cells[g, m, k]
                if r["status"] != "ok":
                    row.append(ERROR[r["status"]])
                elif ratio and base is None:
                    row.append("—")
                elif ratio:
                    x = base / r["seconds"]
                    row.append((fmt(x, 2 if x >= 0.1 else 4) + "×", x, metric))
                else:
                    x = r[metric]
                    row.append((fmt(x), x, metric))
            rows.append(row)
        table(f"{mode}_{metric}", title, grammar + ". " + note, ["Граф"] + names[int(ratio):],
              [240] + [104]*(8-int(ratio)), rows, borders)
    for start in (0, 16):
        ids = [str(n) for n in range(start, start+16)]
        if start:
            ids.append("Am")
        rows = []
        for g, m in tasks:
            row = [g]
            for v in ids:
                r = cells[g, m, v]
                row.append((fmt(r["seconds"]), r["seconds"], "seconds")
                           if "seconds" in r else ERROR[r["status"]])
            rows.append(row)
        table(f"{mode}_from_{start}", "Время решателя по номерам конфигураций, с",
              grammar + ". В заголовках указаны номера режимов из таблицы флагов.",
              ["Граф"] + [v if v != "Am" else "-Am" for v in ids],
              [240] + [86]*len(ids), rows, borders)


def scatter(graphs, cells):
    """Relate solver time to graph size for the fixed control configuration."""
    title = "Время решателя, с"
    ticks = [0.01, 0.1, 1, 10, 100]
    im = Image.new("RGB", (2000, 900), "white")
    draw = ImageDraw.Draw(im)
    draw.text((40, 30), title + "   ·   -Am", font=font(20, True), fill=INK)
    for n in range(2, 8):
        x = 170 + (n-2)*350
        draw.line((x, 135, x, 750), "#d8e1eb", 2)
        draw.text((x, 790), f"{10**n:,}".replace(",", " "), anchor="mm", font=font(13, False), fill=SLATE)
    draw.text((1045, 858), "Число вершин", anchor="mm", font=font(15, True), fill=INK)

    def y(value):
        return 750 - 615 * log2(value/ticks[0]) / log2(ticks[-1]/ticks[0])

    for val in ticks:
        draw.line((170, y(val), 1920, y(val)), "#c3d1de", 2)
        draw.text((142, y(val)), str(val).replace(".", ","), anchor="rm", font=font(13, False), fill=SLATE)
    for mode, cx, text in [("original", 950, "Исходная"), ("rewritten", 1310, "Муравьёв (2024)")]:
        def point(x, h):
            box = (x-12, h-12, x+12, h+12)
            if mode == "original":
                draw.ellipse(box, fill=BLUE, outline="white", width=2)
            else:
                draw.rectangle(box, fill="#cc5715", outline="white", width=2)
        point(cx, 60)
        draw.text((cx+30, 60), text, anchor="lm", font=font(15, False), fill=INK)
        for r in graphs:
            k = r["graph"], mode, "Am"
            if k in cells:
                point(170 + (log10(int(r["vertices"]))-2)*350, y(cells[k]["seconds"]))
    im.save(PNG / "vertices_seconds.png")


def overview(cells):
    by_category = defaultdict(list)
    for (g, m, v), a in cells.items():
        if v == "0":
            by_category[a["category"]].append((a, cells[g, m, "Am"]))
    rows = []
    for category, data in [*by_category.items(), (None, sum(by_category.values(), []))]:
        pairs = [(a["seconds"], b["seconds"]) for a, b in data if "seconds" in a and "seconds" in b]
        a, b = map(sum, zip(*pairs))
        ratios = [x/y for x, y in pairs]
        rows.append([CATEGORIES.get(category, "Всего"), f"{len(pairs)} из {len(data)}",
                     f"{sum(x > 1 for x in ratios)} из {len(pairs)}", fmt(a), fmt(b),
                     (fmt(a/b, 2)+"×", a/b, "ratio"), (fmt(median(ratios), 2)+"×", median(ratios), "ratio")])
    table("overview", "Сравнение GPU по категориям FLPQ",
          "Время — сумма средних, с. Ускорение — отношение сумм. Медиана рассчитана по ускорениям отдельных задач.",
          ["Категория", "Сравнимы", "-Am быстрее", "Без групп, с", "-Am, с", "Ускорение", "Медиана"],
          [246, 118, 138, 130, 116, 128, 124], rows, [len(rows)-1])


def grammar_table(graphs, cells):
    rows = []
    for r in graphs:
        g = r["graph"]
        if (g, "rewritten", "Am") not in cells:
            continue
        a, b = (cells[g, mode, "Am"]["seconds"] for mode in ("original", "rewritten"))
        rows.append([g, f"{int(r['expected']):,}".replace(",", " "), fmt(a), fmt(b),
                     (fmt(a/b, 2)+"×", a/b, "ratio")])
    table("grammars", "Две грамматики FLPQ_Data при одинаковых флагах -Am",
          "Средние пяти запусков в секундах. Для обеих грамматик проверены координаты пар.",
          ["Граф", "Эталон, пар", "Исходная, с", "Муравьёв, с", "Ускорение"],
          [208, 175, 170, 170, 160], rows)


if __name__ == "__main__":
    graphs, cells = load()
    graphs.sort(key=lambda r: list(CATEGORIES).index(r["category"]))
    PNG.mkdir(exist_ok=True)
    overview(cells)
    grammar_table(graphs, cells)
    scatter(graphs, cells)
    for mode in ("original", "rewritten"):
        block(graphs, cells, mode)

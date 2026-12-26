"""Render the verified catalog tables with ReportLab."""
import csv
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "output/pdf/cfpq-gpu-block-catalog.pdf"
CATS = {"biological_uniprot": "Биология", "c_alias_analysis": "Алиасы C",
        "context_sensitive_data_flow": "Потоки данных", "data_provenance": "Происхождение данных",
        "field_sensitive_alias": "Алиасы с полями", "java_points_to": "Указатели Java",
        "name_resolution": "Разрешение имён", "rdf": "RDF"}
NAVY, MUTED, GREEN, RUST = "#102C42", "#40596C", "#00685B", "#A03C24"


def read(folder):
    with (HERE / folder / "summary.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fmt(v, places=4):
    return f"{float(v):.{places}f}".replace(".", ",")


def label(x, y, s, size=9, bold=False, ink=NAVY, right=False, limit=535):
    face = "Strong" if bold else "Body"
    if pdfmetrics.stringWidth(s, face, size) > limit:
        raise ValueError(f"Text too wide: {s}")
    pdf.setFont(face, size)
    pdf.setFillColor(HexColor(ink))
    (pdf.drawRightString if right else pdf.drawString)(x, y, s)


def band(y, height, ink):
    pdf.setFillColor(HexColor(ink))
    pdf.rect(29, y, 537, height, fill=1, stroke=0)


def title(page, heading, note):
    label(30, 807, "CFRA   /   FLPQ     +     CUDA", 9, True, GREEN)
    label(565, 807, "26.12.2026    /    RTX 3060 Laptop   6 ГиБ", 9, False, MUTED, True)
    label(30, 774, heading, 21, True)
    label(30, 754, note, 10, False, MUTED)
    band(47, 0.6, "#B3C5CC")
    label(30, 31, "CFG_bench   /   incremental   /   среднее пяти измерений SolverTime", 8.5, False, MUTED)
    label(565, 31, f"{page}   /   3", 9, True, GREEN, True)


def table(y, rows, step=15.1, total=True, borrow=False):
    band(y-5, 19, NAVY)
    for x, name in [(35, "Грамматика" if borrow else "Категория FLPQ"), (148, "Граф"),
                    (339, "Меток" if borrow else "Групп"), (414, "Штатный, с"),
                    (487, "С borrow, с" if borrow else "С block, с"), (559, "Изменение")]:
        label(x, y+1, name, 8.6, True, "#FFFFFF", x > 300)
    prev = ""
    a = b = 0.
    for i, row in enumerate(rows):
        y -= step
        cat = (("Исходная" if row["mode"] == "original" else "Переписанная")
               if borrow else CATS[row["category"]])
        if i % 2 == 0:
            band(y-4.8, step, "#F1F6F7")
        if prev != cat or borrow:
            label(35, y, cat, 8.6, True, limit=110)
        prev = cat
        label(148, y, row["graph"], 9, limit=149)
        if row.get("status", "ok") != "ok":
            label(559, y, "Ошибка памяти в обоих режимах", 8.8, True, RUST, True)
            continue
        a += float(row["standard_s"])
        candidate = row["borrow_s" if borrow else "block_s"]
        b += float(candidate)
        label(339, y, row["labels" if borrow else "groups"], 9, False, MUTED, True)
        values(y, row["standard_s"], candidate, float(row["change_pct"]))
    if total:
        y -= 20
        band(y-6, 20, "#DFEEEB")
        label(35, y, "Сумма средних по задачам с точным ответом", 9, True)
        values(y, a, b, 100*(b/a-1), True)


def values(y, a, b, change, bold=False):
    for x, val in [(414, a), (487, b)]:
        label(x, y, fmt(val), 9, bold, NAVY, True, 67)
    label(559, y, f"{change:+.2f}%".replace(".", ","), 9, True, GREEN if change < 0 else RUST, True, 64)


def group(rows):
    return sorted(rows, key=lambda r: (list(CATS).index(r["category"]), r["graph"]))


if __name__ == "__main__":
    for directory, name, bold in [
        ("C:/Windows/Fonts", "arial", "arialbd"),
        ("/usr/share/fonts/truetype/liberation2", "LiberationSans-Regular", "LiberationSans-Bold")]:
        if (Path(directory) / (name + ".ttf")).exists():
            for face, filename in [("Body", name), ("Strong", bold)]:
                pdfmetrics.registerFont(TTFont(face, str(Path(directory) / (filename + ".ttf"))))
            break
    else:
        raise RuntimeError("Install Arial or Liberation Sans")
    OUT.parent.mkdir(exist_ok=True, parents=True)
    pdf = Canvas(str(OUT), pagesize=A4, invariant=1)
    pdf.setTitle("Блочное умножение на GPU. Сравнение на графах FLPQ")
    rows = read("data")
    original, rewritten = (group([r for r in rows if r["mode"] == mode]) for mode in ("original", "rewritten"))
    if (len(original), len(rewritten)) != (40, 10):
        raise ValueError("Unexpected catalog")
    title(1, "Блочное умножение на GPU", "Исходная грамматика  /  40 графов  /  8 категорий FLPQ")
    table(723, original)
    label(30, 74, "Группы показывают, сколько раз CUDA объединила произведения в один блок за запуск.", 9)
    label(30, 60, "Отрицательное изменение означает сокращение времени. При нуле групп упаковка не выполнялась.", 9)
    pdf.showPage()
    title(2, "Переписанные грамматики", "Готовые версии Муравьёва из FLPQ  /  10 графов  /  7 задач с точными ответами")
    table(720, rewritten, 19)
    label(30, 478, "Повторная проверка замедлений", 15, True)
    label(30, 458, "Отдельная серия для задач, где в первом сравнении время выросло минимум на 5%.", 9.5)
    label(30, 443, "Для jython использована переписанная грамматика, для остальных графов исходная.", 9.5)
    table(413, read("repeat") + read("jython"), 19, total=False)
    label(30, 298, "Как читать результаты", 15, True)
    for i, line in enumerate([
        "Одна сборка CFRA и cuBool. В штатном режиме включены 12 оптимизаций. Режим all,block",
        "дополнительно объединяет произведения для одного результата внутри каждой фазы.",
        "",
        "Замеры чередовались. Время включает планирование и итерации с синхронизацией CUDA.",
        "Загрузка данных, проверка координат и опрос памяти выполнялись вне измерений.",
        "",
        "Все 40 задач с исходной грамматикой прошли проверку пар в обоих режимах. С переписанной",
        "грамматикой на трёх графах ошибка памяти возникла ещё до первого умножения. Эти графы",
        "исключены из суммы. Повторные проверки показаны отдельно.",
    ]):
        label(30, 273 - 15*i, line, 10, False, MUTED)
    band(77, 48, "#DFEEEB")
    label(40, 105, "Решение по умолчанию", 10, True, GREEN)
    label(40, 89, "Сохранить штатную конфигурацию. Включение block для всего каталога не дало общего ускорения.", 9.5)
    pdf.showPage()
    title(3, "Чтение входных матриц без копий", "Отдельный эксперимент  /  8 графов из восьми категорий  /  10 задач")
    other = HERE.parent / "2026-12-26-borrow-inputs"
    table(720, read(other / "sample"), 18, borrow=True)
    label(30, 485, "Повторная серия", 15, True)
    table(451, read(other / "repeat"), 18, False, True)
    label(30, 301, "Что изменилось на GPU", 15, True)
    for i, line in enumerate([
        "Флаг borrow разрешает читать неизменяемые входные матрицы прямо из видеопамяти",
        "в первой итерации. Столбец «Меток» показывает, для скольких меток не понадобилась копия.",
        "",
        "Наибольший вклад в первую серию дал luindex с переписанной грамматикой. На нём",
        "пропущено 1 738 копий матриц. Без этой задачи сумма средних снизилась на 1,04%.",
        "В обеих сериях block выключен. Для каждого режима проверены точные пары.",
    ]):
        label(30, 278 - 15*i, line, 10, False, MUTED)
    band(77, 89, "#FAF0E9")
    label(40, 145, "Ограничение памяти", 10, True, RUST)
    label(40, 126, "На трёх дополнительных задачах с переписанной грамматикой ошибка cuBool сохранилась.", 9.5)
    label(40, 110, "На jackson вычисление дошло до умножения. На tradebeans и tradesoap ошибка возникла", 9.5)
    label(40, 94, "при построении входных матриц. Эти задачи исключены из сравнения времени.", 9.5)
    pdf.save()
    print(OUT)

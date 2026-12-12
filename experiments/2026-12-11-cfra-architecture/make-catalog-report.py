"""Build the offline CFRA report from checked-in paired runs, without dependencies."""
import argparse
from html import escape
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
GPU = "checkpoint-to-row-bits"
CPU = "fastmatrix-row-bits"


def read(name):
    return [json.loads(line) for line in (HERE / f"{name}.jsonl").read_text().splitlines()]


def fmt(value):
    return f"{value:.3f}".replace(".", ",")


def pair_count(n):
    word = "пар"
    if not 11 <= n % 100 <= 14:
        if n % 10 == 1:
            word = "пара"
        elif 2 <= n % 10 <= 4:
            word = "пары"
    return f"{n:,} {word}".replace(",", " ")


def verify():
    subprocess.run([sys.executable, HERE / "summarize-fastmatrix.py", HERE / CPU],
                   check=True, stdout=subprocess.DEVNULL)
    gpu = json.loads((HERE / f"{GPU}-paired-builds.json").read_text())["variants"]
    cpu = json.loads((HERE / f"{CPU}-builds.json").read_text())
    actual = gpu["candidate"]
    if (actual["binary_sha256"] != cpu["gpu"] or
            actual["library_sha256"] not in cpu["libraries"].values()):
        raise ValueError("Mismatched installed CUDA files")
    for tag, variant in (("cuda-shared-right-batch", "baseline"), ("row-bits", "candidate")):
        hashes = [l.split()[0] for l in (HERE / f"{tag}-installed.sha256").read_text().splitlines()]
        if hashes != [gpu[variant][k] for k in ("binary_sha256", "library_sha256")]:
            raise ValueError(f"{variant}: different build")
    references = {r["graph"]: r for sub in ("exact-pairs", "exact-rest") for r in read(f"row-bits-{sub}")}
    data = read(GPU + "-paired")
    names = list(dict.fromkeys(r["graph"] for r in data))
    if len(names) != 17 or set(names) != set(references):
        raise ValueError("Incomplete GPU data")
    for graph in names:
        ref = references[graph]
        rows = [r for r in data if r["graph"] == graph]
        if (len(rows) != 2 or rows[0]["order"] != rows[1]["order"][::-1]
                or any(r["inputs"] != ref["inputs"] or r["grammar"] != ref["grammar"]
                       or any(v["pairs"] != ref["reference"]["pairs"] for v in r["variants"].values())
                       for r in rows)):
            raise ValueError(f"{graph}: incompatible pairs")
    cpu_data = [r for r in read(CPU + "-paired") if r["phase"] == "measure"]
    checks = read(CPU + "-exact")
    if (len(cpu_data) != 64 or {r["graph"] for r in checks} != set(names) - {"apache"}
            or any(r["status"] != "exact" for r in checks)
            or any(not v["ok"] for r in cpu_data for v in r["variants"].values())):
        raise ValueError("CPU results are incomplete")
    for r in cpu_data:
        ref = references[r["graph"]]
        if (r["hashes"]["cfra_graph"] != ref["inputs"]["graph.txt"]
                or r["hashes"]["grammar"] != ref["inputs"][ref["grammar"]]):
            raise ValueError(f"{r['graph']}: CPU and GPU series use different input files")
    for r in checks:
        if r["gpu_pairs_sha256"] != references[r["graph"]]["reference"]["exports"][0]["sha256"]:
            raise ValueError(f"Different relation on {r['graph']}")
    return names, data, cpu_data, references


def comparison(a, b):
    pct = 100 * (b / a - 1)
    cls = "gain" if pct < 0 else "loss"
    delta = f"{pct:+.2f}%".replace(".", ",").replace("-", "−")
    # Bars use a common scale within the row only.
    lengths = [x / max(a, b) * 100 for x in (a, b)]
    bars = "".join(f'<i style="width:{w:.3f}%"></i>' for w in lengths)
    return (f'<td>{fmt(a)}</td><td>{fmt(b)}</td><td class="{cls}">{delta}</td>'
            f'<td class="chart">{bars}</td>')


def panel(mode, title, caption, names, data, references):
    cpu = mode == "cpu"
    keys = ("cpu", "gpu") if cpu else ("baseline", "candidate")
    metric = "analysis_seconds" if mode == "analysis" else "wall_seconds"
    label = "FastMatrix" if cpu else "080c018"
    rows = []
    total = [0, 0]
    for graph in names:
        sample = [r["variants"] for r in data if r["graph"] == graph]
        if not sample:
            rows.append(f'<tr><th>{escape(graph)}</th><td colspan="4" class="missing">'
                        'CPU исчерпал лимит памяти в предыдущем опыте. Повтор исключён.</td></tr>')
            continue
        a, b = [median(r[k][metric] for r in sample) for k in keys]
        if graph != "gson":
            total[0] += a
            total[1] += b
        pairs = pair_count(references[graph]["reference"]["pairs"])
        extra = " · вне суммы" if graph == "gson" else ""
        rows.append(f'<tr><th>{escape(graph)}<small>{pairs}{extra}</small></th>'
                    + comparison(a, b) + '</tr>')
    count = 15 if cpu else 16
    return f"""<section class="{mode}"><h2>{title}</h2><p>{caption}</p>
    <div class="scroll"><table><thead><tr><th>Граф</th><th>{label}, с</th>
    <th>CFRA, с</th><th>Изменение</th><th class="chart">{label} / CFRA</th></tr></thead>
    <tbody><tr class="total"><th>Сумма · {count} графов</th>{comparison(*total)}</tr>
    {''.join(rows)}</tbody></table></div></section>"""


PAGE = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CFRA · Время решения CFPQ</title>
<style>
*{box-sizing:border-box}body{background:#f4f7f9;color:#142d40;margin:0;font:16px/1.45 system-ui,sans-serif}
main{width:min(980px,96%);margin:32px auto}h1{font-size:clamp(23px,4vw,36px);line-height:1.16;margin:9px 0}
h2{font-size:20px;margin:0}p{margin:8px 0 16px;color:#405a6b}header{padding:0 10px 6px}
header b{font:600 13px monospace;letter-spacing:1px;color:#06665f}
input{position:absolute;opacity:0}label{border-radius:8px;display:inline-block;padding:10px 16px;cursor:pointer;font-weight:600}
input:checked+label{background:#124a59;color:white}input:focus-visible+label{outline:3px solid #e8a336}
section{display:none;background:white;border-radius:12px;padding:22px;margin-top:12px;border:1px solid #d5e0e6}
#wall:checked~.wall,#analysis:checked~.analysis,#cpu:checked~.cpu{display:block}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:8px 10px;border-bottom:1px solid #e6edf2;text-align:right;white-space:nowrap}th:first-child{text-align:left}
thead{color:#455c69;font-size:14px}.total{background:#e5f4f3;font-weight:700}
small{display:block;font-weight:400;color:#536879;font-size:12px}
.gain{color:#006950}.loss{color:#a63a0a}.missing{text-align:left;white-space:normal;color:#845326}
.chart{width:23%;text-align:left}i{display:block;height:6px;border-radius:2px;background:#8396b0;margin:3px 0}
i+i{background:#087665}footer{margin:14px 10px;font-size:14px;color:#405a6b}
@media(max-width:720px){.chart{display:none}section{padding:12px}label,td,th{font-size:13px;padding:7px 5px}
th:first-child{max-width:122px;white-space:normal;overflow-wrap:anywhere}main{margin:16px auto}}
@media print{main{margin:0;width:100%}section{display:block;break-before:page;padding:0;border:0}.wall{break-before:auto}
label,header{display:none}td,th{font-size:11px;padding:3px 6px}small{font-size:9px}h2{font-size:17px}p,footer{font-size:11px}}
</style><main><header><b>CFRA / CUDA 12.4 · 12.12.2026</b>
<h1>Сколько времени занимает решение CFPQ</h1>
<p>RTX 3060 Laptop · Core i7-11370H · FLPQ_Data 6.0.0 · incremental</p></header>
<input type="radio" name="view" id="wall" checked><label for="wall">Весь запуск</label>
<input type="radio" name="view" id="analysis"><label for="analysis">Только анализ</label>
<input type="radio" name="view" id="cpu"><label for="cpu">Сравнение с CPU</label>
@PANELS@
<footer>Во всех таблицах приведены медианы в секундах. В сумму входит одна медиана каждого основного графа.
Отрицательный процент означает сокращение времени. Серые полосы показывают исходное время, зелёные — новую CFRA.
Масштаб полос отдельный для каждой строки. Проценты рассчитаны до округления. Проверка координат выполнялась отдельно.
<br>CFRA a3d322c6 · cuBool bccce7f0 · Контрольная точка 080c018 · FastMatrix ce2a4ca</footer></main></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    names, data, cpu_data, refs = verify()
    captions = [
        ("wall", "Полное время двух CUDA-сборок", "От запуска до завершения программы, включая чтение входа, "
         "подготовку CUDA и вычисления. Две пары процессов на граф с обратным порядком второй пары. "
         "Точные ответы совпали на всех 17 задачах. Время контрольной точки на apache заметно различалось "
         "между сериями. Без apache полное время сократилось на 28,19%. На leela после шести пар "
         "сохранился рост на 1,28%.", data),
        ("analysis", "Время анализа в двух CUDA-сборках", "Внутренний таймер Incremental от начала планирования "
         "до вычисления последней дельты. Те же запуски, что в первой таблице. Эту величину нельзя напрямую "
         "сопоставлять с внутренним таймером FastMatrix.", data),
        ("cpu", "Полное время FastMatrix и CFRA", "Отдельная серия на тех же задачах. Один прогрев и четыре "
         "измеряемые пары со сменой порядка. Множества пар совпали на 16 доступных задачах. "
         "У FastMatrix лимит адресного пространства 6400 МиБ.", cpu_data)]
    panels = "".join(panel(mode, title, caption, names, runs, refs) for mode, title, caption, runs in captions)
    args.out.write_text(PAGE.replace("@PANELS@", panels), encoding="utf-8")


if __name__ == "__main__":
    main()

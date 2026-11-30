"""Render the overnight medians as a PNG for sharing."""
import csv
from math import ceil, floor, log10
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

directory = Path(sys.argv[1])
with (directory / "summary.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
series = {
    "CFL_adv CPU": ("CPU · CFL_adv", "#334155"),
    "CFRA GPU without cache": ("GPU · без кеша", "#2563eb"),
    "CFRA GPU with cache": ("GPU · с кешем", "#047857"),
}
graphs = list(dict.fromkeys(row["graph"] for row in rows))
times = [log10(float(row["wall_s"])) for row in rows if row["wall_s"]]
if not times:
    raise SystemExit("No complete benchmark series to plot")
lo, hi = floor(min(times)), max(floor(min(times)) + 1, ceil(max(times)))
width, left, right = 1160, 370, 970
height = 180 + 116 * len(graphs)
image = Image.new("RGB", (width, height), "white")
draw = ImageDraw.Draw(image)
regular = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 21)
bold = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
title = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)
ink = "#142940"
draw.text((34, 23), "CFPQ: полное время запуска", font=title, fill=ink)
draw.text((34, 76), "Медианы пяти замеров · секунды · логарифмическая шкала", font=regular, fill=ink)

def position(log_seconds):
    return left + (log_seconds - lo) * (right - left) / (hi - lo)

axis = height - 58
for tick in range(lo, hi + 1):
    x = position(tick)
    draw.line((x, 112, x, axis), fill="#dce4ee", width=2)
    draw.text((x, axis + 9), f"{10**tick:g}".replace(".", ","), font=regular, fill=ink, anchor="mt")
for index, graph in enumerate(graphs):
    y = 120 + index * 116
    draw.text((34, y + 29), graph, font=bold, fill=ink)
    for offset, (key, (label, color)) in enumerate(series.items()):
        row = next(row for row in rows if row["graph"] == graph and row["implementation"] == key)
        h = y + 30 * offset
        draw.text((177, h), label, font=regular, fill=color)
        if row["wall_s"]:
            seconds = float(row["wall_s"])
            x = position(log10(seconds))
            draw.ellipse((x - 6, h + 5, x + 6, h + 17), fill=color)
            draw.text((x + 12, h), f"{seconds:.3f}".replace(".", ","), fill=color, font=regular)
        else:
            draw.text((left + 12, h), "неполная серия", fill=ink, font=regular)
image.save(directory / "comparison.png")

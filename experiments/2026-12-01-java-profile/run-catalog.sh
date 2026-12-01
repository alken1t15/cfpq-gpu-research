set -eu
out=data/flpq-all/pack-count-meta-catalog
mkdir "$out"
python3 - "$out/cases.csv" <<'PY'
import csv
import sys
from pathlib import Path
sources = (Path("experiments/2026-11-21-flpq-gpu-suite/benchmark-cases.csv"),
           Path("experiments/2026-11-27-flpq-expanded/cases.csv"))
with open(sys.argv[1], "w", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=("graph", "grammar"))
    writer.writeheader()
    for path in sources:
        with path.open(newline="", encoding="utf-8-sig") as src:
            writer.writerows(csv.DictReader(src))
PY
for variant in baseline trial; do
    rc=0
    python3 scripts/check-gpu-flpq-data.py --pack-count-meta "$variant" --algo incremental \
        --timeout 1200 --case-list "$out/cases.csv" --out "$out/$variant" || rc=$?
    printf '%s\t%s\n' "$variant" "$rc" >> "$out/status.tsv"
done

#!/usr/bin/env bash
set -euo pipefail
out=${1:?Specify a new output directory}
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock -n 9
mkdir "$out"
printf 'graph,grammar\njsonpath,name_resolution.cnf\n' > "$out/cases.csv"
overall=0
run() {
    local variant=$1 order=$2 monitor rc=0
    echo "START $order $variant $(date -Is)"
    nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu,temperature.gpu \
        --format=csv -l 1 > "$out/$order-$variant-gpu.csv" 2>"$out/$order-$variant-monitor.stderr" &
    monitor=$!
    python3 scripts/check-gpu-flpq-data.py --pack-count-meta "$variant" --algo incremental \
        --timeout 1200 --case-list "$out/cases.csv" --out "$out/$order-$variant" || rc=$?
    kill "$monitor" 2>/dev/null || true
    wait "$monitor" 2>/dev/null || true
    printf '%s\t%s\t%s\n' "$order" "$variant" "$rc" >> "$out/status.tsv"
    if (( rc != 0 )); then overall=1; fi
}
run baseline first
run trial first
if (( overall == 0 )); then
    run trial reverse
    run baseline reverse
fi
printf '%s\n' "$overall" > "$out/exit-code"
exit "$overall"

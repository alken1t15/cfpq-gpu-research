#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-01-java-profile
out=data/flpq-all/matrix-timing-night
timer="$out/cubool-timer.so"
gcc-13 -std=gnu11 -O2 -shared -fPIC -I src/cfra/cuBool/cubool/include +    "$experiment/cubool-timer.c" -ldl -o "$timer"

build_flag=--integrated-merge-metadata
if [[ -f data/flpq-all/gpu-mxm-small-bin-scan/manifest.json ]]; then
    build_flag=--small-bin-scan
fi
printf '%s\n' "$build_flag" > "$out/build-selection.txt"
flock -w 5400 data/flpq-all/overnight-count-host-bins.lock +    python3 scripts/check-gpu-flpq-data.py "$build_flag" --algo incremental +    --matrix-timer "$timer" --timeout 1200 --case-list "$experiment/store-filter-cases.csv" +    --out "$out/catalog"

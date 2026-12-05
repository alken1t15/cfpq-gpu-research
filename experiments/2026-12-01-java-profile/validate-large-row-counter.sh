#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-01-java-profile
data=data/flpq-all
out="$data/gpu-mxm-large-row-counter"
build=build/gpu-mxm-large-row-counter
library="$build/cuBool/cubool/libcubool.so"
relations="$data/mxm-large-row-counter-relations"

exec 9>"$data/overnight-count-host-bins.lock"
flock 9
mkdir "$out"
CFRA_BUILD_DIR="$PWD/$build" bash scripts/build-wsl-gpu.sh > "$out/build.log" 2>&1
python3 "$experiment/check-large-mxm-duplicates.py" "$library" "$out/large-rows.json"
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/boundaries.json" > "$out/boundaries.log"
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu > "$out/mxm.log"
python3 scripts/probe-matrix-primitives.py "$library" --gpu --difference-boundaries --disjoint-union > "$out/primitives.log"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" > "$out/edge-cases.log"
python3 "$experiment/check-relations.py" "$relations" --large-row-counter
python3 "$experiment/profile-heavy-graphs.py" --build gpu-mxm-large-row-counter --manifest "$relations/manifest.json" \
  --out "$data/large-row-counter-trace" unigraph_3
python3 scripts/check-gpu-flpq-data.py --large-row-counter --algo incremental --timeout 1200 \
  --case-list "$experiment/store-filter-cases.csv" --out "$data/large-row-counter-catalog"

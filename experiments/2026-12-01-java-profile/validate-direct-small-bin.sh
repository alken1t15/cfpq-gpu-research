#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-01-java-profile
data=data/flpq-all
out="$data/gpu-mxm-direct-small-bin"
build=build/gpu-mxm-direct-small-bin
library="$build/cuBool/cubool/libcubool.so"
relations="$data/mxm-direct-small-bin-relations"

exec 9>"$data/overnight-count-host-bins.lock"
flock 9
mkdir -p "$out"
test -x "$build/cfra"
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu > "$out/mxm.log"
python3 scripts/probe-matrix-primitives.py "$library" --gpu --difference-boundaries --disjoint-union > "$out/primitives.log"
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/boundaries.json" > "$out/boundaries.log"
python3 "$experiment/check-large-mxm-duplicates.py" "$library" "$out/large-rows.json"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" > "$out/edge-cases.log"
python3 "$experiment/check-relations.py" "$relations" --direct-small-bin
python3 "$experiment/profile-heavy-graphs.py" --build gpu-mxm-direct-small-bin --manifest "$relations/manifest.json" \
  --out "$data/heavy-graphs-trial-trace" jiaozi
python3 scripts/check-gpu-flpq-data.py --direct-small-bin --algo incremental --timeout 1200 \
  --case-list "$experiment/store-filter-cases.csv" --out "$data/direct-small-bin-catalog"

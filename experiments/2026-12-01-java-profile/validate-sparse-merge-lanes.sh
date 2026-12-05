#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-01-java-profile
data=data/flpq-all
out="$data/gpu-mxm-sparse-merge-lanes"
build=build/gpu-mxm-sparse-merge-lanes
library="$build/cuBool/cubool/libcubool.so"
relations="$data/mxm-sparse-merge-lanes-relations"

exec 9>"$data/overnight-count-host-bins.lock"
flock 9
test -x "$build/cfra"
python3 scripts/probe-matrix-primitives.py "$library" --gpu --difference-boundaries --disjoint-union > "$out/primitives.log"
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu > "$out/mxm.log"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" > "$out/edge-cases.log"
python3 "$experiment/check-relations.py" "$relations" --sparse-merge-lanes
python3 "$experiment/profile-heavy-graphs.py" --build gpu-mxm-sparse-merge-lanes --manifest "$relations/manifest.json" \
  --out "$data/sparse-merge-lanes-trace" jiaozi
python3 scripts/check-gpu-flpq-data.py --sparse-merge-lanes --algo incremental --timeout 1200 \
  --case-list "$experiment/store-filter-cases.csv" --out "$data/sparse-merge-lanes-catalog"

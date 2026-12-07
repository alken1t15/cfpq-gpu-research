#!/usr/bin/env bash
set -euo pipefail
data=data/flpq-all
exp=experiments/2026-12-01-java-profile
out="$data/gpu-name-push-support"
build=build/gpu-name-push-support
relations="$data/name-push-support-relations"
exec 9>"$data/overnight-count-host-bins.lock"
flock -n 9
mkdir "$out"
CFRA_BUILD_DIR="$PWD/$build" bash scripts/build-wsl-gpu.sh >"$out/build.log" 2>&1
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" >"$out/edge-cases.log"
python3 "$exp/check-relations.py" "$relations" --name-push-support
python3 "$exp/profile-heavy-graphs.py" --build "${build#build/}" --manifest "$relations/manifest.json" \
  --out "$data/name-push-support-candidate-trace" jsonpath
python3 scripts/check-gpu-flpq-data.py --name-push-support --algo incremental --timeout 1200 \
  --case-list "$exp/store-filter-cases.csv" --out "$data/name-push-support-catalog"

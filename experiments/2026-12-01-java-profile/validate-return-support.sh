#!/usr/bin/env bash
set -euo pipefail
data=data/flpq-all
exp=experiments/2026-12-01-java-profile
out="$data/gpu-return-support"
build=build/gpu-return-support
relations="$data/return-support-relations"
exec 9>"$data/overnight-count-host-bins.lock"
flock -n 9
mkdir "$out"
CFRA_BUILD_DIR="$PWD/$build" bash scripts/build-wsl-gpu.sh >"$out/build.log" 2>&1
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" >"$out/edge-cases.log"
python3 "$exp/check-relations.py" "$relations" --return-support
python3 "$exp/profile-heavy-graphs.py" --build gpu-mxm-shared-count-allocation \
  --manifest "$data/mxm-shared-count-allocation-relations/manifest.json" \
  --out "$data/return-support-baseline-trace" xz
python3 "$exp/profile-heavy-graphs.py" --build gpu-return-support --manifest "$relations/manifest.json" \
  --out "$data/return-support-candidate-trace" xz

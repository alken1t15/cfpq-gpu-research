#!/usr/bin/env bash
set -euo pipefail
data=data/flpq-all
exp=experiments/2026-12-01-java-profile
out="$data/gpu-mxm-warp-small-bin"
build=build/gpu-mxm-warp-small-bin
library="$build/cuBool/cubool/libcubool.so"
exec 9>"$data/overnight-count-host-bins.lock"
flock -n 9
mkdir "$out"
CFRA_BUILD_DIR="$PWD/$build" bash scripts/build-wsl-gpu.sh >"$out/build.log" 2>&1
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/boundaries.json" >"$out/boundaries.log"
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu >"$out/mxm.log"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" >"$out/edge-cases.log"
python3 "$exp/check-relations.py" "$data/mxm-warp-small-bin-relations" --warp-small-bin
python3 "$exp/profile-heavy-graphs.py" --build gpu-mxm-warp-small-bin \
  --manifest "$data/mxm-warp-small-bin-relations/manifest.json" --out "$data/warp-small-bin-trace" jiaozi

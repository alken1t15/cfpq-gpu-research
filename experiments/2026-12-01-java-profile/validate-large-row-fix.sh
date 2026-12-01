#!/usr/bin/env bash
set -euo pipefail

name=${1:-gpu-large-row-fix}
out="data/flpq-all/$name"
build="build/$name"
experiment=experiments/2026-12-01-java-profile
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock -n 9
mkdir "$out"
export CFRA_BUILD_DIR="$PWD/$build"
bash scripts/build-wsl-gpu.sh > "$out/build.log" 2>&1
library="$build/cuBool/cubool/libcubool.so"
python3 "$experiment/check-large-mxm-duplicates.py" "$library" "$out/large-rows.json"
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu > "$out/mxm.log"
python3 scripts/probe-matrix-primitives.py "$library" --gpu > "$out/primitives.log"
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/boundaries.json" > "$out/boundaries.log"
echo "Matrix regressions passed"

#!/usr/bin/env bash
set -euo pipefail
out=$(realpath "$1")
exp=experiments/2026-12-11-cfra-architecture
build=build/gpu-private-pool
library=$build/cuBool/cubool/libcubool.so
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
mkdir "$out/pool"
CFRA_BUILD_DIR="$PWD/$build" bash scripts/build-wsl-gpu.sh >"$out/pool/build.log" 2>&1
export CUBOOL_CUDA_PRIVATE_POOL=1
python3 scripts/probe-matrix-primitives.py "$library" --gpu --difference-boundaries --disjoint-union >"$out/pool/primitives.json"
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu >"$out/pool/mxm.log"
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/pool/boundaries.json" >"$out/pool/boundaries.log"
python3 experiments/2026-12-01-java-profile/check-large-mxm-duplicates.py "$library" "$out/pool/large-rows.json"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/pool/semantic" >"$out/pool/semantic.log"
unset CUBOOL_CUDA_PRIVATE_POOL
python3 "$exp/compare-libraries.py" "$library" "$library" --pool --graphs jsonpath avrora --pairs 1 --out "$out/pool/relations"
echo 'Completed pool validation'

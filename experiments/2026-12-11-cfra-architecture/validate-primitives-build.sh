#!/usr/bin/env bash
set -euo pipefail

exp=experiments/2026-12-11-cfra-architecture
out=$(realpath -m "$1")
build=$(realpath -m build/gpu-cubool-validated-primitives)
library="$build/cuBool/cubool/libcubool.so"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
mkdir "$out"

git rev-parse HEAD >"$out/source-sha.txt"
CFRA_BUILD_DIR="$build" bash scripts/build-wsl-gpu.sh >"$out/build.log" 2>&1
sha256sum "$build/cfra" "$library" >"$out/build-sha256.txt"
env -u LD_PRELOAD LD_LIBRARY_PATH="$(dirname "$library")" ldd "$build/cfra" >"$out/ldd.txt"
grep -F "libcubool.so => $library " "$out/ldd.txt"

python3 "$exp/check-transpose.py" "$library" >"$out/transpose.json"
python3 "$exp/check-empty-csr.py" "$library" >"$out/empty-csr.log"
python3 "$exp/check-ordered-build.py" "$out" "$library" materialization.jsonl
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu >"$out/mxm.log"
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/mxm-boundaries.json" >"$out/mxm-boundaries.log"
python3 scripts/probe-matrix-primitives.py "$library" --gpu --difference-boundaries --disjoint-union \
    >"$out/primitives.json"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge-cases" >"$out/edge-cases.log"
python3 "$exp/run-cfra.py" catalog --binary "$build/cfra" --library-dir "$(dirname "$library")" \
    --out "$out/catalog" >"$out/catalog.log"

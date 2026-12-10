#!/usr/bin/env bash
set -euo pipefail

exp=experiments/2026-12-11-cfra-architecture
out=$1
build=build/gpu-cubool-empty-csr
reference=build/gpu-name-push-support/cuBool/cubool/libcubool.so
candidate="$build/libcubool.so"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
mkdir "$out"

if python3 "$exp/check-empty-csr.py" "$reference" --single-row >"$out/baseline.log" 2>&1; then
    echo "Expected the baseline reduction of one empty row to fail" >&2
    exit 1
fi
grep -F 'Reduce2 on 1 empty rows produced 1 entries' "$out/baseline.log"
python3 "$exp/rebuild-primitive.py" empty-csr "$build" >"$out/build.log" 2>&1
python3 "$exp/check-empty-csr.py" "$candidate" >"$out/candidate.log"
python3 scripts/check-cubool-mxm-pairs.py "$candidate" --gpu >"$out/mxm.log"
python3 scripts/check-gpu-mxm-boundaries.py "$candidate" "$out/boundaries.json" >"$out/boundaries.log"

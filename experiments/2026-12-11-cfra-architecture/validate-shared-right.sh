#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if (($# != 1)); then
    echo "Usage: bash validate-shared-right.sh NEW_OUTPUT_DIR" >&2
    exit 2
fi
out=$1
mkdir -- "$out"
suite=experiments/2026-12-11-cfra-architecture
base=build/gpu-shared-right-baseline
trial=build/gpu-shared-right-candidate
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9

sha256sum -c "$suite/cuda-sparse-left-mxm-workspace-installed.sha256"
cmp "$base/cfra" src/cfra/build-gpu-cuda124/cfra
cmp "$base/cuBool/cubool/libcubool.so" src/cfra/build-gpu-cuda124/cuBool/cubool/libcubool.so
sha256sum "$base/cfra" "$base/cuBool/cubool/libcubool.so" +          "$trial/cfra" "$trial/cuBool/cubool/libcubool.so" > "$out/builds.sha256"
nvidia-smi > "$out/device.txt"
python3 "$suite/check-shared-right.py" "$trial/cuBool/cubool/libcubool.so"
python3 scripts/check-gpu-mxm-boundaries.py "$trial/cuBool/cubool/libcubool.so" "$out/mxm.json"
python3 scripts/check-edge-cases.py --gpu-build "$trial" --out "$out/edge"
python3 "$suite/run-shared-right-diagnostics.py" exact --graphs jiaozi avrora jsonpath --out "$out/exact"
python3 "$suite/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$trial/cfra" --out "$out/paired"
python3 "$suite/summarize-shared-right.py" "$out/paired/results.jsonl" --slow > "$out/repeat-graphs.txt"
read -r -a repeat < "$out/repeat-graphs.txt" || true
if (("${#repeat[@]}" > 0)); then
    python3 "$suite/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$trial/cfra" +        --out "$out/repeat" --graphs "${repeat[@]}"
fi
python3 "$suite/run-shared-right-diagnostics.py" profile --graphs jsonpath avrora --out "$out/profile"

#!/usr/bin/env bash
# Use identical CFRA binaries for both uninstrumented variants.
set -euo pipefail
if (($# != 3)); then
    echo "Usage: $0 VERIFIED_CFRA_BUILD GRID_CUDA_BUILD NEW_OUTPUT_DIR" >&2
    exit 2
fi
base=$1
trial=$2
out=$3
suite=experiments/2026-12-11-cfra-architecture
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
mkdir "$out"
git rev-parse HEAD > "$out/base-source.txt"
mkdir "$out/base-src"
git archive HEAD src/cfra | tar -xf - -C "$out/base-src"
sha256sum "$base/cfra" "$base/cuBool/cubool/libcubool.so" "$trial/cuBool/cubool/libcubool.so" > "$out/builds.sha256"
cmp "$base/cfra" src/cfra/build-gpu-cuda124/cfra
cmp "$base/cuBool/cubool/libcubool.so" src/cfra/build-gpu-cuda124/cuBool/cubool/libcubool.so
nvidia-smi > "$out/device.txt"
python3 "$suite/check-shared-right.py" "$base/cuBool/cubool/libcubool.so"
python3 "$suite/check-shared-right.py" "$trial/cuBool/cubool/libcubool.so"
diag=(--checkpoint "$base" --base-tree "$out/base-src" --trial "$trial")
python3 -u "$suite/run-shared-right-diagnostics.py" exact "${diag[@]}" --graphs jiaozi avrora jsonpath --out "$out/exact" > "$out/exact.log"
pair=(--baseline "$base/cfra" --candidate "$base/cfra" --candidate-library-dir "$trial/cuBool/cubool")
python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/paired"
python3 "$suite/summarize-shared-right.py" "$out/paired/results.jsonl" --slow > "$out/repeat-graphs.txt"
read -r -a repeat < "$out/repeat-graphs.txt" || true
if (("${#repeat[@]}" > 0)); then
    python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/repeat" --graphs "${repeat[@]}"
fi
python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/control" --graphs jsonpath avrora luindex gson
python3 -u "$suite/run-shared-right-diagnostics.py" profile "${diag[@]}" --graphs jsonpath avrora --out "$out/profile" > "$out/profile.log"
sha256sum -c "$out/builds.sha256"

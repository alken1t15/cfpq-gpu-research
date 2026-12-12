#!/usr/bin/env bash
# Historical reproduction of 8f67010 against cdd7ad4, from the repository root.
# Requires build/gpu-recursive-factor and the matching installed CUDA files.
# Create the cfra-row-bits-src worktree and a new output directory as in row-bits.md.
set -euo pipefail
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
base=build/gpu-recursive-factor
suite=experiments/2026-12-11-cfra-architecture
tree=build/cfra-row-bits-src
trial=build/gpu-row-bits-cuda124
out=data/flpq-all/architecture-2026-12-11/row-bits
sha256sum -c "$suite/recursive-factor-installed.sha256"
sha256sum -c "$out/base.sha256"
test "$(git --git-dir=.git/worktrees/cfra-row-bits-src --work-tree="$tree" rev-parse HEAD)" = 8f670108e0fb91e5e96ef3dc9ce8a625b4fca9eb
git --git-dir=.git/worktrees/cfra-row-bits-src --work-tree="$tree" diff --exit-code HEAD -- src/cfra
git --git-dir=.git/worktrees/cfra-row-bits-src --work-tree="$tree" rev-parse HEAD > "$out/trial-source.txt"
git diff --exit-code "$(cat "$out/base-source.txt")" -- src/cfra
mkdir "$out/base-src"
git archive "$(cat "$out/base-source.txt")" src/cfra | tar -xf - -C "$out/base-src"
nvidia-smi > "$out/device.txt"
CFRA_BUILD_DIR="$PWD/$trial" bash "$tree/scripts/build-wsl-gpu.sh"
sha256sum "$trial/cfra" "$trial/cuBool/cubool/libcubool.so" > "$out/candidate.sha256"
for kind in base candidate; do
    lib="$base/cuBool/cubool/libcubool.so"
    if [[ "$kind" == candidate ]]; then lib="$trial/cuBool/cubool/libcubool.so"; fi
    python3 "$suite/check-shared-right.py" "$lib"
    python3 "$tree/scripts/check-gpu-mxm-boundaries.py" "$lib" "$out/$kind-mxm.json"
done
python3 scripts/check-edge-cases.py --gpu-build "$trial" --out "$out/candidate-edge"
g++-13 -O3 -std=c++20 -Wall -Wextra "$suite/check-large-reference.cpp" -o "$out/check-large-reference"
diag=(--checkpoint "$base" --base-tree "$out/base-src" --trial "$trial")
pair=(--baseline "$base/cfra" --candidate "$base/cfra" --candidate-library-dir "$trial/cuBool/cubool")
python3 -u "$suite/run-shared-right-diagnostics.py" exact "${diag[@]}" --checker "$out/check-large-reference" --graphs unigraph_3 --out "$out/exact-pairs" > "$out/exact-pairs.log"
python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/control" --graphs unigraph_3
python3 -u "$suite/run-shared-right-diagnostics.py" profile "${diag[@]}" --graphs unigraph_3 --out "$out/profile" > "$out/profile.log"
python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/paired"
python3 "$suite/summarize-shared-right.py" "$out/paired/results.jsonl" --slow > "$out/repeat-graphs.txt"
read -r -a repeat < "$out/repeat-graphs.txt" || true
if (("${#repeat[@]}" > 0)); then
  python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/repeat" --graphs "${repeat[@]}"
fi
python3 -u "$suite/run-shared-right-diagnostics.py" exact "${diag[@]}" --checker "$out/check-large-reference" --graphs atom airflow luindex xz xz_field_sensitive_alias django generations leela nab_field_sensitive_alias unigraph_1 gson arch apache avrora jiaozi jsonpath --out "$out/exact-rest" > "$out/exact-rest.log"
sha256sum -c "$out/base.sha256"
sha256sum -c "$out/candidate.sha256"
sha256sum -c "$suite/recursive-factor-installed.sha256"

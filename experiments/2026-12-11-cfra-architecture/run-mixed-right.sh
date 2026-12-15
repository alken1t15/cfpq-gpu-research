#!/usr/bin/env bash
# Run from the repository root in Linux. Both builds must already exist.
set -euo pipefail
suite=experiments/2026-12-11-cfra-architecture
out=data/flpq-all/architecture-2026-12-11/mixed-right
base=build/gpu-mixed-base
trial=build/gpu-mixed-right
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
check() {
    sha256sum -c "$suite/row-bits-installed.sha256"
    sha256sum -c "$out/base.sha256"
    sha256sum -c "$out/candidate.sha256"
    git diff --exit-code "$(cat "$out/trial-source.txt")" -- src/cfra/src src/cfra/cuBool/cubool/sources \
        src/cfra/cuBool/cubool/include src/cfra/cuBool/deps/nsparse-um/include
}
diag=(--checkpoint "$base" --base-tree "$out/base-src" --trial "$trial" --link-trial)
pair=(--baseline "$base/cfra" --candidate "$trial/cfra")
check
for step in "$@"; do
    echo "$(date -Is) $step"
    case "$step" in
      tests)
        lib="$trial/cuBool/cubool/libcubool.so"
        python3 "$suite/check-status-codes.py" "$lib"
        python3 "$suite/check-shared-right.py" "$lib" --mixed
        python3 scripts/check-gpu-mxm-boundaries.py "$lib" "$out/candidate-mxm.json" > "$out/candidate-mxm.log"
        python3 scripts/check-edge-cases.py --gpu-build "$trial" --out "$out/candidate-edge" > "$out/edge.log"
        g++-13 -O3 -std=c++20 -Wall -Wextra "$suite/check-large-reference.cpp" -o "$out/check-large-reference"
        ;;
      exact)
        python3 -u "$suite/run-shared-right-diagnostics.py" exact "${diag[@]}" --checker "$out/check-large-reference" \
          --graphs atom airflow luindex xz xz_field_sensitive_alias django generations leela nab_field_sensitive_alias unigraph_1 gson arch apache avrora jiaozi jsonpath unigraph_3 \
          --out "$out/exact" > "$out/exact.log"
        ;;
      paired)
        test "$(wc -l < "$out/exact/results.jsonl")" = 17
        python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/paired" > "$out/paired.log"
        python3 "$suite/summarize-shared-right.py" "$out/paired/results.jsonl" --slow > "$out/repeat-graphs.txt"
        ;;
      repeat)
        read -r -a repeat < "$out/repeat-graphs.txt" || true
        if ((${#repeat[@]})); then
            python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/repeat" --graphs "${repeat[@]}" > "$out/repeat.log"
        fi
        ;;
      control)
        python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" \
          --graphs jiaozi unigraph_3 luindex leela airflow atom xz_field_sensitive_alias avrora jsonpath \
          --out "$out/control" > "$out/control.log"
        ;;
      extra)
        python3 "$suite/summarize-shared-right.py" "$out/paired/results.jsonl" "$out/repeat/results.jsonl" \
          "$out/control/results.jsonl" --slow > "$out/extra-graphs.txt"
        read -r -a repeat < "$out/extra-graphs.txt" || true
        if ((${#repeat[@]})); then
            for i in 1 2; do
                python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" \
                  --graphs "${repeat[@]}" --out "$out/extra-$i" > "$out/extra-$i.log"
            done
        fi
        ;;
      profile)
        python3 -u "$suite/run-shared-right-diagnostics.py" profile "${diag[@]}" \
          --graphs avrora jiaozi jsonpath gson unigraph_3 apache --out "$out/profile" > "$out/profile.log"
        ;;
      *) echo "Unknown stage: $step" >&2; exit 1 ;;
    esac
    check
done
date -Is

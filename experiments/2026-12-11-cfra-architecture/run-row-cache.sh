#!/usr/bin/env bash
# Run from the repository root in Linux. Both builds must already exist.
set -euo pipefail
suite=experiments/2026-12-11-cfra-architecture
out=${ROW_CACHE_OUT:-data/flpq-all/architecture-2026-12-11/row-cache}
base=${ROW_CACHE_BASE:-build/gpu-cache-base}
trial=${ROW_CACHE_TRIAL:-build/gpu-cache-trial}
installed_sha=${ROW_CACHE_SHA:-$suite/row-scan-installed.sha256}
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
check() {
    sha256sum -c "$installed_sha"
    sha256sum -c "$out/base.sha256"
    sha256sum -c "$out/candidate.sha256"
    git diff --exit-code "$(cat "$out/trial-source.txt")" -- src/cfra/src src/cfra/cuBool/cubool/sources \
        src/cfra/cuBool/cubool/include src/cfra/cuBool/deps/nsparse-um/include
}
diag=(--checkpoint "$base" --base-tree "$out/base-src" --trial "$trial" --link-trial)
pair=(--baseline "$base/cfra" --candidate "$trial/cfra")
if [[ ${ROW_CACHE_SAME_EXE:-0} == 1 ]]; then
    # Compare only the two shared libraries with the same verified executable.
    pair=(--baseline "$base/cfra" --candidate "$base/cfra" --candidate-library-dir "$trial/cuBool/cubool")
fi
check
for step in "$@"; do
    echo "$(date -Is) $step"
    case "$step" in
      tests)
        lib="$trial/cuBool/cubool/libcubool.so"
        root=src/cfra/cuBool/cubool
        /usr/local/cuda-12.4/bin/nvcc -ccbin /usr/bin/g++-11 -std=c++14 -O3 -arch=sm_86 -DCUBOOL_PLATFORM_LINUX -DCUBOOL_WITH_CUDA -DCUBOOL_RELEASE -I"$root/include" -I"$root/sources" "$suite/check-row-cache.cu" -L"$trial/cuBool/cubool" -lcubool -o "$out/check-row-cache"
        LD_LIBRARY_PATH="$PWD/$trial/cuBool/cubool" "$out/check-row-cache"
        python3 "$suite/check-row-scan.py" "$lib" > "$out/candidate-scan.json"
        python3 "$suite/check-small-merge.py" "$lib" > "$out/candidate-merge.json"
        python3 "$suite/check-witnesses.py" "$trial" > "$out/candidate-witness.json"
        cmp "$out/base-witness.json" "$out/candidate-witness.json"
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
        # Second complete pass in reverse catalog order. Keep the extra task last.
        python3 - "$out/paired/results.jsonl" > "$out/control-graphs.txt" <<'PY'
import json, sys
with open(sys.argv[1]) as source:
    names = [json.loads(line)["graph"] for line in source][::2]
if len(set(names)) != 17 or names[-1] != "gson":
    raise ValueError(names)
print(" ".join([*reversed(names[:-1]), names[-1]]))
PY
        read -r -a graphs < "$out/control-graphs.txt"
        python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" \
          --graphs "${graphs[@]}" --out "$out/control" > "$out/control.log"
        ;;
      extra)
        python3 "$suite/summarize-shared-right.py" "$out/control/results.jsonl" --slow > "$out/extra-graphs.txt"
        read -r -a graphs < "$out/extra-graphs.txt" || true
        if ((${#graphs[@]})); then
            python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" \
              --graphs "${graphs[@]}" --out "$out/extra" > "$out/extra.log"
        fi
        ;;
      confirm)
        test "$(wc -l < "$out/control/results.jsonl")" = 34
        python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" \
            --graphs apache generations luindex airflow jsonpath xz_field_sensitive_alias avrora atom arch unigraph_1 \
                xz django jiaozi nab_field_sensitive_alias unigraph_3 leela gson --out "$out/confirm" > "$out/confirm.log"
        ;;
      recheck)
        python3 "$suite/summarize-shared-right.py" "$out/confirm/results.jsonl" --slow > "$out/recheck-graphs.txt"
        read -r -a graphs < "$out/recheck-graphs.txt" || true
        if ((${#graphs[@]})); then
            python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" \
                --graphs "${graphs[@]}" --out "$out/recheck" > "$out/recheck.log"
        fi
        ;;
      extended)
        python3 -u "$suite/run-shared-right-diagnostics.py" profile "${diag[@]}" --witness-phases \
            --graphs atom airflow luindex xz xz_field_sensitive_alias arch django generations leela nab_field_sensitive_alias unigraph_1 \
            --out "$out/extended" > "$out/extended.log"
        ;;
      profile)
        python3 -u "$suite/run-shared-right-diagnostics.py" profile "${diag[@]}" --witness-phases \
          --graphs avrora jiaozi jsonpath gson unigraph_3 apache --out "$out/profile" > "$out/profile.log"
        ;;
      *) echo "Unknown stage: $step" >&2; exit 1 ;;
    esac
    check
done
date -Is

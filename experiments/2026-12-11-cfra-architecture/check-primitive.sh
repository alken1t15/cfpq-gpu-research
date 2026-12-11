#!/usr/bin/env bash
set -euo pipefail

exp=experiments/2026-12-11-cfra-architecture
baseline_dir=${4:-build/gpu-name-push-support/cuBool/cubool}
baseline=$baseline_dir/libcubool.so
primitive=$1
out=$2
build=${3:-build/gpu-primitive-$primitive}
candidate=$build/libcubool.so
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
mkdir "$out"
python3 "$exp/rebuild-primitive.py" "$primitive" "$build" --baseline-dir "$baseline_dir" >"$out/build.log" 2>&1
if [[ $primitive == transpose ]]; then
    python3 "$exp/check-transpose.py" "$baseline" >"$out/transpose-original.log" 2>&1 || {
        grep -q 'Unexpected nnz 0, expected 1' "$out/transpose-original.log" || exit 1
    }
    python3 "$exp/rebuild-primitive.py" transpose --core-only "$build-core" \
        --baseline-dir "$baseline_dir" >"$out/build-core.log" 2>&1
    baseline=$build-core/libcubool.so
    python3 "$exp/check-transpose.py" "$baseline" >"$out/transpose-base.json"
    python3 "$exp/check-transpose.py" "$candidate" >"$out/transpose-trial.json"
else
    python3 experiments/2026-12-01-java-profile/check-large-mxm-duplicates.py "$candidate" "$out/large-rows.json"
    python3 scripts/check-cubool-mxm-pairs.py "$candidate" --gpu >"$out/mxm.log"
    python3 scripts/check-gpu-mxm-boundaries.py "$candidate" "$out/boundaries.json" >"$out/boundaries.log"
fi
python3 scripts/probe-matrix-primitives.py "$candidate" --gpu --difference-boundaries --disjoint-union >"$out/primitives.json"
for run in base1 trial1 trial2 base2; do
    case "$run" in
        base*) library=$baseline ;;
        trial*) library=$candidate ;;
    esac
    python3 "$exp/bench-primitives.py" "$library" --repeats 25 --out "$out/$run.jsonl"
done
echo "Completed $primitive"

#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-11-cfra-architecture
baseline=build/gpu-name-push-support/cuBool/cubool/libcubool.so
candidate=build/gpu-cubool-self-difference/libcubool.so
out=$1

exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9

python3 "$experiment/build-self-difference.py" build/gpu-cubool-self-difference
for run in base1 trial1 trial2 base2; do
    case "$run" in
        base*) library=$baseline ;;
        trial*) library=$candidate ;;
    esac
    python3 "$experiment/bench-primitives.py" "$library" --out "$out/self-difference-$run.jsonl"
done
python3 scripts/probe-matrix-primitives.py "$candidate" --gpu --difference-boundaries --disjoint-union \
    >"$out/self-difference-primitives.json"

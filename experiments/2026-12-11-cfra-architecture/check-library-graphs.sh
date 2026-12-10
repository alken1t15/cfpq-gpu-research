#!/usr/bin/env bash
set -euo pipefail

out=$(realpath "$1")
exp=experiments/2026-12-11-cfra-architecture
lib=build/gpu-name-push-support/cuBool/cubool/libcubool.so
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
if [[ -s "$out/primitive-multiply/base2.jsonl" ]]; then
    python3 "$exp/compare-libraries.py" "$lib" build/gpu-primitive-multiply/libcubool.so \
        --graphs jsonpath jiaozi --pairs 1 --out "$out/mxm-short-relations"
fi
if [[ -s "$out/ordered-build/base2.jsonl" ]]; then
    python3 "$exp/compare-libraries.py" "$lib" "$out/ordered-build/libcubool.so" \
        --graphs jsonpath --pairs 1 --out "$out/ordered-build-relations"
fi

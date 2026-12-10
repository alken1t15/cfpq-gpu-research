#!/usr/bin/env bash
set -euo pipefail

out=$(realpath "$1")
runner=experiments/2026-12-11-cfra-architecture/run-cfra.py
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 "$runner" compare --baseline ../cfra-architecture-src --graphs jsonpath \
    --baseline-first --pairs 1 --out "$out/live-label-reverse"
python3 "$runner" catalog --binary build/gpu-live-input-labels/cfra --out "$out/live-label-catalog"
python3 "$runner" profile --candidate-only --graphs jsonpath --out "$out/live-label-trace"

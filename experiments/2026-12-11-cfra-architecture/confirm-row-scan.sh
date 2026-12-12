#!/usr/bin/env bash
# Third complete pass, with large and short cases interleaved.
set -euo pipefail
out=data/flpq-all/architecture-2026-12-11/row-scan
suite=experiments/2026-12-11-cfra-architecture
base=build/gpu-scan-base
trial=build/gpu-scan-trial
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$suite/small-merge-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"
git diff --exit-code "$(cat "$out/trial-source.txt")" -- src/cfra
test "$(wc -l < "$out/control/results.jsonl")" = 34
python3 -u "$suite/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$trial/cfra" \
    --graphs apache generations luindex airflow jsonpath xz_field_sensitive_alias avrora atom arch unigraph_1 \
             xz django jiaozi nab_field_sensitive_alias unigraph_3 leela gson --out "$out/confirm-fresh" > "$out/confirm-fresh.log"
sha256sum -c "$suite/small-merge-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"

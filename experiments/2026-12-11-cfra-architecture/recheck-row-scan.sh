#!/usr/bin/env bash
# Preserve the third pass. Repeat affected graphs and the high-variance case.
set -euo pipefail
out=data/flpq-all/architecture-2026-12-11/row-scan
suite=experiments/2026-12-11-cfra-architecture
base=build/gpu-scan-base
trial=build/gpu-scan-trial
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$suite/small-merge-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"
git diff --exit-code "$(cat "$out/trial-source.txt")" -- src/cfra
test "$(wc -l < "$out/confirm-fresh/results.jsonl")" = 34
python3 "$suite/summarize-shared-right.py" "$out/confirm-fresh/results.jsonl" --slow > "$out/recheck-graphs.txt"
read -r -a graphs < "$out/recheck-graphs.txt" || true
# Add the largest previously observed regression unless already selected.
if [[ " ${graphs[*]} " != *" apache "* ]]; then graphs+=(apache); fi
python3 -u "$suite/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$trial/cfra" \
    --graphs "${graphs[@]}" --out "$out/recheck" > "$out/recheck.log"
sha256sum -c "$suite/small-merge-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"

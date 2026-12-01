#!/usr/bin/env bash
set -euo pipefail
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock -n 9
out=data/flpq-all/pack-count-integrated-bench
mkdir "$out"
status=0
for graph in luindex avrora xz; do
    echo "START $graph $(date -Is)"
    rc=0
    python3 scripts/check-gpu-empty-fill-alias.py --pack-count-meta-integrated \
        --graph "$graph" --skip-regressions >"$out/$graph.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$graph" "$rc" >>"$out/status.tsv"
    echo "END $graph exit=$rc $(date -Is)"
    if (( rc != 0 )); then status=1; fi
done
printf '%s\n' "$status" >"$out/exit-code"
exit "$status"

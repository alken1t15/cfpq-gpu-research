#!/usr/bin/env bash
set -euo pipefail
out=${1:?Specify a new output directory}
experiment=experiments/2026-11-30-airflow-luindex
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock -n 9
mkdir -p "$(dirname "$out")"
mkdir "$out"
exec > >(tee "$out/queue.log") 2>&1
status=0
stage() {
    local name=$1 rc=0
    shift
    echo "START $name $(date -Is)"
    "$@" >"$out/$name.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$name" "$rc" >>"$out/status.tsv"
    if (( rc != 0 )); then status=1; fi
}
stage inputs python3 scripts/prepare-cfg-bench.py --case-list "$experiment/cases.csv" --out "$out/inputs"
stage cpu env CUDA_VISIBLE_DEVICES= LD_LIBRARY_PATH=/root/cfpq-homka/local/lib \
    python3 scripts/run-cfg-bench.py --repo /root/cfpq-homka/CFG_bench --inputs "$out/inputs" --out "$out/cpu"
while IFS=, read -r graph grammar; do
    stage "gpu-$graph" python3 scripts/trial-store-column-blocks.py --case-list "$experiment/cases.csv" --graph "$graph" \
        --compare-cache --pairs 5 --out "$out/gpu-$graph"
done < <(tail -n +2 "$experiment/cases.csv")
stage summary python3 "$experiment/summarize.py" "$out"
printf '%s\n' "$status" >"$out/exit-code"
exit "$status"

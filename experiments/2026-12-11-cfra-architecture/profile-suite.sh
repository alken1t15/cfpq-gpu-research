#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-11-cfra-architecture
out=$(realpath "$1")
cpu_repo=/root/cfpq-homka/CFG_bench
perf=/usr/lib/linux-tools/5.15.0-202-generic/perf
library=build/gpu-name-push-support/cuBool/cubool/libcubool.so
ncu=/tmp/cfra-ncu-2026.1.1/opt/nvidia/nsight-compute/2026.1.1/ncu

exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9

stage() {
    local name=$1 rc=0
    shift
    if [[ -f "$out/profile-status.tsv" ]] && grep -Fxq "$name"$'\t0' "$out/profile-status.tsv"; then
        return 0
    fi
    printf 'START %s\n' "$name"
    "$@" >"$out/$name.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$name" "$rc" >>"$out/profile-status.tsv"
    printf 'END %s exit=%s\n' "$name" "$rc"
    return "$rc"
}

stage primitive-benchmark python3 "$experiment/bench-primitives.py" "$library" \
    --out "$out/primitive-timings.jsonl" || :
stage matrix-correctness python3 scripts/probe-matrix-primitives.py "$library" \
    --gpu --difference-boundaries --disjoint-union || :
if [[ -x "$ncu" ]]; then
    stage nsight-compute-kernel "$ncu" --target-processes all --kernel-name regex:count_nz_pwarp_row --launch-count 1 \
        --section SpeedOfLight --section WarpStateStats --section MemoryWorkloadAnalysis \
        --export "$out/primitive-ncu-kernel" python3 "$experiment/bench-primitives.py" "$library" \
        --repeats 1 --out "$out/primitive-ncu-kernel-timings.jsonl" || :
fi
awk -F, '$1 != "arch"' "$out/cases.csv" >"$out/cpu-priority-cases.csv"
if stage cpu-priority-inputs python3 scripts/prepare-cfg-bench.py --case-list "$out/cpu-priority-cases.csv" \
    --out "$out/cpu-priority-inputs"; then
    stage cpu-priority-baseline env LD_LIBRARY_PATH=/root/cfpq-homka/local/lib python3 scripts/run-cfg-bench.py \
        --repo "$cpu_repo" --inputs "$out/cpu-priority-inputs" --timeout 420 --out "$out/cpu-priority-baseline" || :
    stage cpu-jsonpath-perf env LD_LIBRARY_PATH=/root/cfpq-homka/local/lib "$perf" record \
        -e cycles -F 199 -o "$out/jsonpath.perf.data" -- "$cpu_repo/build/cfg_bench" \
        -t -a CFL_adv -efbl -c "$out/cpu-priority-inputs/jsonpath/case.csv" || :
    if [[ -s "$out/jsonpath.perf.data" ]]; then
        stage cpu-jsonpath-symbols "$perf" report --stdio --no-children -i "$out/jsonpath.perf.data" || :
    fi
fi
stage jsonpath-traces python3 "$experiment/run-cfra.py" profile --graphs jsonpath --out "$out/jsonpath-traces" || :
stage java-traces python3 "$experiment/run-cfra.py" profile --baseline-only --graphs gson avrora \
    --out "$out/java-traces" || :
stage java-lazy-traces python3 "$experiment/run-cfra.py" profile --baseline-only --algo lazy --graphs gson avrora \
    --out "$out/java-lazy-traces" || :
stage base-trace python3 "$experiment/run-cfra.py" profile --baseline-only --algo base --graphs arch \
    --out "$out/base-trace" || :

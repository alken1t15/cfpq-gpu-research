#!/usr/bin/env bash
# Install only after accepting the results. Reuse the measured objects and
# change only the CMake linker's runtime search path to the standard build.
set -euo pipefail
suite=experiments/2026-12-11-cfra-architecture
case "${1:-}" in
    --rows)
        out=data/flpq-all/architecture-2026-12-11/product-rows
        base=build/gpu-rows-base
        trial=build/gpu-rows-trial
        previous="$suite/product-output-installed.sha256"
        ;;
    --product)
        out=data/flpq-all/architecture-2026-12-11/product-output
        base=build/gpu-product-base
        trial=build/gpu-product-trial
        previous="$suite/merge-output-installed.sha256"
        ;;
    "")
        out=data/flpq-all/architecture-2026-12-11/merge-output
        base=build/gpu-output-base
        trial=build/gpu-output-trial
        previous="$suite/row-cache-lazy-installed.sha256"
        ;;
    *) echo "Usage: $0 [--product|--rows]" >&2; exit 2 ;;
esac
installed=src/cfra/build-gpu-cuda124
lib=cuBool/cubool/libcubool.so
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$previous" "$out/base.sha256" "$out/candidate.sha256"
cmp "$installed/cfra" "$base/cfra"
cmp "$installed/$lib" "$base/$lib"
git diff --exit-code "$(cat "$out/trial-source.txt")" -- src/cfra
test "$(wc -l < "$out/exact/results.jsonl")" = 17
test "$(wc -l < "$out/paired/results.jsonl")" = 34
test "$(wc -l < "$out/profile/results.jsonl")" = 6
test "$(wc -l < "$out/control/results.jsonl")" = 34
test "$(wc -l < "$out/confirm/results.jsonl")" = 34
test "$(cat "$out/full.exit")" = 0
if [[ ${1:-} == --rows ]]; then
    grep -q '^228 prepared products and row counts' "$out/coverage.log"
    grep -q '^456 products passed' "$out/coverage.log"
    grep -q '^140 full CSR checks passed' "$out/coverage-merge.log"
    python3 "$suite/verify-merge-output.py" --rows --before-install
    cmp "$out/candidate.sha256" "$suite/product-rows-candidate.sha256"
elif [[ ${1:-} == --product ]]; then
    grep -q '^456 products passed' "$out/coverage.log"
    grep -q '^140 full CSR checks passed' "$out/coverage-merge.log"
    python3 "$suite/verify-merge-output.py" --product --before-install
    cmp "$out/candidate.sha256" "$suite/product-output-candidate.sha256"
else
    test "$(wc -l < "$out/review1/results.jsonl")" = 8
    test "$(wc -l < "$out/review2/results.jsonl")" = 8
fi
test "$(wc -l < "$out/micro.jsonl")" = 6
cmp "$out/coverage.log" "$out/fallback.log"
test "$(wc -l < "$out/extended/results.jsonl")" = 11
for f in CMakeFiles/cfra.dir/flags.make cuBool/cubool/CMakeFiles/cubool.dir/flags.make cuBool/cubool/CMakeFiles/cubool.dir/link.txt; do
    cmp "$trial/$f" "$installed/$f"
done
python3 - "$trial" "$installed" "$out" <<'PY'
from pathlib import Path
import shlex, subprocess, sys
trial, installed, out = [Path(p).resolve() for p in sys.argv[1:]]
link = Path("CMakeFiles/cfra.dir/link.txt")
a, b = [shlex.split((p/link).read_text()) for p in (trial,installed)]
if [arg.replace(str(trial),str(installed)) if arg.startswith("-Wl,-rpath,") else arg for arg in a] != b:
    raise RuntimeError("Unexpected change to CMake link command")
for args,name in [(a,"cfra-recheck"), (b,"cfra-installed")]:
    args[args.index("-o")+1] = str(out/name)
    subprocess.run(args,cwd=trial,check=True)
PY
cmp "$out/cfra-recheck" "$trial/cfra"
cmp "$out/cfra-installed" "$base/cfra"
LD_LIBRARY_PATH="$PWD/$trial/cuBool/cubool" ldd "$out/cfra-installed" | grep -F "$PWD/$trial/$lib"
rollback() {
    cp "$base/cfra" "$installed/cfra"
    cp "$base/$lib" "$installed/$lib"
    sha256sum -c "$previous"
}
trap rollback ERR
cmake --build "$installed" --target cfra -j2
cmp "$installed/cfra" "$out/cfra-installed"
cp "$installed/$lib" "$out/cmake-libcubool.so"
sha256sum "$out/cmake-libcubool.so"
python3 - "$installed/$lib" "$trial/$lib" <<'PY'
from pathlib import Path
import hashlib, re, sys
def canonical(p):
    data = re.sub(rb'tmpxft_[a-f0-9]{8}_', b'tmpxft_00000000_', Path(p).read_bytes())
    print('normalized', p, hashlib.sha256(data).hexdigest())
    return data
if canonical(sys.argv[1]) != canonical(sys.argv[2]):
    raise ValueError('Different code in the standard build')
PY
cp "$trial/$lib" "$installed/$lib"
cmake --build "$installed" --target cfra -j2
cmp "$installed/$lib" "$trial/$lib"
cmp "$installed/cfra" "$out/cfra-installed"
env -u LD_PRELOAD -u LD_LIBRARY_PATH ldd "$installed/cfra" | grep -F "$PWD/$installed/$lib"
LD_LIBRARY_PATH="$PWD/$installed/cuBool/cubool" "$out/check-row-cache"
python3 "$suite/check-witnesses.py" "$installed" > "$out/installed-witness.json"
cmp "$out/candidate-witness.json" "$out/installed-witness.json"
python3 "$suite/check-row-scan.py" "$installed/$lib" > "$out/installed-scan.json"
cmp "$out/candidate-scan.json" "$out/installed-scan.json"
python3 "$suite/check-small-merge.py" "$installed/$lib" > "$out/installed-merge.json"
cmp "$out/candidate-merge.json" "$out/installed-merge.json"
python3 "$suite/check-status-codes.py" "$installed/$lib"
python3 "$suite/check-shared-right.py" "$installed/$lib" --mixed
python3 scripts/check-gpu-mxm-boundaries.py "$installed/$lib" "$out/installed-mxm.json" > "$out/installed-mxm.log"
python3 scripts/check-edge-cases.py --gpu-build "$installed" --out "$out/installed-edge" > "$out/installed-edge.log"
env -u LD_PRELOAD -u LD_LIBRARY_PATH "$installed/cfra" --algo incremental --grammar "$out/installed-edge/name_projection_nested/grammar.cnf" --graph "$out/installed-edge/name_projection_nested/graph.txt" | grep -E '^#SEdges: 1$'
sha256sum "$installed/cfra" "$installed/$lib" > "$out/installed.sha256"
sha256sum -c "$out/installed.sha256"
trap - ERR

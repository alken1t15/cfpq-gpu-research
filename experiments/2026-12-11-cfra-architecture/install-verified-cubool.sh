set -eu
w=$1; prefix=$2; parent=$3
e=experiments/2026-12-11-cfra-architecture
gpu=src/cfra/build-gpu-solver-timing
lib=$gpu/cuBool/cubool/libcubool.so
classes=()
if test -f "$w/limit"; then classes+=(--limit "$(cat "$w/limit")"); fi
if test -f "$w/large-step"; then classes+=(--large-step "$(cat "$w/large-step")"); fi
exec 9>data/flpq-all/overnight-count-host-bins.lock; flock 9
test "$(grep -c '"status": "exact"' $e/$prefix-exact.jsonl)" -eq 40
test "$(grep -c True $w/edge.log)" -eq 60
sha256sum -c "$w/binaries.sha256" "$e/$parent-installed.sha256"
cmp "$gpu/cfra" "$w/cfra"
cmp "$lib" "$w/base/libcubool.so"
cp -p "$w/new/libcubool.so" "$lib.$prefix"
mv "$lib.$prefix" "$lib"
restore() {
 cp -p "$w/base/libcubool.so" "$lib.$prefix"
 mv "$lib.$prefix" "$lib"
}
trap restore ERR
env -u LD_PRELOAD -u LD_LIBRARY_PATH ldd "$gpu/cfra" | grep -F "libcubool.so => $PWD/$lib "
python3 "$e/check-diff-width.py" "$lib" >"$w/installed-tests.json"
cmp "$w/new-tests.json" "$w/installed-tests.json"
if test -f "$w/fill-rows"; then
 python3 "$e/check-fill-rows.py" "$lib" >"$w/installed-fill.json"
 cmp "$w/new-fill.json" "$w/installed-fill.json"
fi
python3 "$e/check-block-budget.py" "$lib" 16 >"$w/installed-boundary.json"
cmp "$w/new-boundary.json" "$w/installed-boundary.json"
if test -f "$w/step"; then
 python3 "$e/check-size-classes.py" "$lib" "$(cat "$w/step")" "${classes[@]}" > "$w/installed-classes.json"
 cmp "$w/new-classes.json" "$w/installed-classes.json"
fi
cfra="$PWD/$gpu/cfra"
cfg="$PWD/build/cfg-bench-cfra-gpu"
casefile="$PWD/$w/inputs/jython/cfg/jython/case.csv"
(cd "$cfg" && env -u LD_PRELOAD -u LD_LIBRARY_PATH CFRA_BIN="$cfra" OMP_NUM_THREADS=4 ./build/cfg_bench -t -a CFRA_gpu -c "$casefile") >"$w/installed-smoke.log"
grep '561720' "$w/installed-smoke.log"
cmp "$lib" "$w/new/libcubool.so"
sha256sum "$gpu/cfra" "$lib" > "$e/$prefix-installed.sha256"
sha256sum -c "$e/$prefix-installed.sha256" "$e/compact-indexed-installed.sha256"
trap - ERR

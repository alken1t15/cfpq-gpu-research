set -eu
w=$(realpath "$1")
e=experiments/2026-12-11-cfra-architecture
gpu=src/cfra/build-gpu-solver-timing
export TMPDIR="$w"
classes=()
if test -f "$w/limit"; then classes+=(--limit "$(cat "$w/limit")"); fi
if test -f "$w/large-step"; then classes+=(--large-step "$(cat "$w/large-step")"); fi
exec 9>data/flpq-all/overnight-count-host-bins.lock; flock 9
sha256sum -c "$w/binaries.sha256"
base=$(sha256sum "$w/base/libcubool.so"|cut -d' ' -f1)
cmp "$gpu/cfra" "$w/cfra"
case "${2:-}" in
 "" ) installed=base ;;
 --installed-new) installed=new ;;
 *) echo "Expected work directory and optional --installed-new" >&2; exit 2 ;;
esac
cmp "$gpu/cuBool/cubool/libcubool.so" "$w/$installed/libcubool.so"
for v in base new; do
 lib="$w/$v/libcubool.so"
 echo "tests $v"
 python3 "$e/check-diff-width.py" "$lib" >"$w/$v-tests.json"
 if test -f "$w/fill-rows"; then python3 "$e/check-fill-rows.py" "$lib" >"$w/$v-fill.json"; fi
 python3 "$e/check-block-budget.py" "$lib" 16 >"$w/$v-boundary.json"
 python3 "$e/check-small-merge.py" "$lib" --disjoint >"$w/$v-disjoint.json"
 if test -f "$w/step"; then python3 "$e/check-size-classes.py" "$lib" "$(cat "$w/step")" "${classes[@]}" >"$w/$v-classes.json"; fi
 python3 "$e/check-difference-dimensions.py" --typed-errors "$lib" >"$w/$v-dimensions.log"
 python3 scripts/check-gpu-mxm-boundaries.py "$lib" "$w/$v-mxm.json" >"$w/$v-mxm.log"
 python3 "$e/check-shared-right.py" "$lib" --mixed >"$w/$v-shared.log"
done
echo 'exact before'
python3 "$e/check-bitmap.py" "$w" --graphs jython jackson apache unigraph_3 >"$w/exact.jsonl"
echo 'series'
python3 "$e/run-bitmap-pairs.py" "$w" --baseline-sha256 "$base" >"$w/series.log"
python3 "$e/summarize-bitmap.py" "$w/series/results.jsonl" >"$w/first.csv"
echo 'repeat'
python3 "$e/run-bitmap-pairs.py" "$w" --baseline-sha256 "$base" --name repeat --reverse >"$w/repeat.log"
python3 "$e/summarize-bitmap.py" "$w/series/results.jsonl" --repeat "$w/repeat/results.jsonl" >"$w/combined.csv"
python3 "$e/summarize-diff-output.py" "$w/series/results.jsonl" "$w/repeat/results.jsonl" >"$w/summary.csv"
head -3 "$w/summary.csv"
echo 'exact rest'
remaining=$(python3 -c "import json; print(' '.join(x for x in json.load(open('$w/series/manifest.json'))['graphs'] if x not in {r['graph'] for r in map(json.loads,open('$w/exact.jsonl'))}))")
python3 "$e/check-bitmap.py" "$w" --graphs $remaining >"$w/exact-rest.jsonl"
echo 'edge tests'
python3 scripts/check-edge-cases.py --gpu-build "$gpu" --library-dir "$w/new" --out "$w/edge" >"$w/edge.log"
echo 'profiles'
python3 "$e/check-bitmap.py" "$w" --profile --graphs jackson jython apache arch tradebeans junit5 gson x264 nab pandas >"$w/profiles.jsonl"
python3 "$e/profile-block-budget.py" "$w" >"$w/api.jsonl"
echo 'recheck'
short=$(python3 -c "import csv; print(' '.join(x['graph'] for x in csv.DictReader(open('$w/combined.csv')) if float(x['saved_pct'])<=-3 or float(x['saved'])<=-0.020))")
echo "$short" >"$w/short.txt"
if [ -n "$short" ]; then
 for n in 1 2; do
  reverse=
  if [ $((n%2)) = 0 ]; then reverse=--reverse; fi
  python3 "$e/run-bitmap-pairs.py" "$w" --baseline-sha256 "$base" --name "short$n" $reverse --graphs $short >"$w/short$n.log"
 done
fi
sha256sum -c "$w/binaries.sha256"
echo 'done'

set -eu
w=$(realpath "$1")
e=experiments/2026-12-11-cfra-architecture
d=$w/affected
export TMPDIR="$w"
exec 9>data/flpq-all/overnight-count-host-bins.lock; flock 9
sha256sum -c "$w/binaries.sha256"
mkdir -p "$d"/{base,new}
cp "$w/cfra" "$d/"
for v in base new; do cp "$w/$v/libcubool.so" "$d/$v/"; done
ln -s "$(realpath "$w/inputs")" "$d/inputs"
base=$(sha256sum "$d/base/libcubool.so"|cut -d' ' -f1)
graphs=(sphinx leela_field_sensitive_alias go_hierarchy pandas)
python3 "$e/run-bitmap-pairs.py" "$d" --graphs "${graphs[@]}" --baseline-sha256 "$base" > "$d/series.log"
python3 "$e/run-bitmap-pairs.py" "$d" --graphs "${graphs[@]}" --baseline-sha256 "$base" --name repeat --reverse > "$d/repeat.log"
python3 "$e/check-bitmap.py" "$d" --profile --graphs "${graphs[@]}" > "$d/profiles.jsonl"
python3 "$e/profile-block-budget.py" "$d" > "$d/api.jsonl"
sha256sum -c "$w/binaries.sha256"

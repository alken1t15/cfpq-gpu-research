#!/usr/bin/env bash
# Compare a CFRA-only change to a fixed CUDA build, retaining all outputs.
# Run from the repository root in Linux. The baseline must provide both runtime files.
set -euo pipefail
if (($# != 4 && $# != 5)); then
    echo "Usage: $0 BASE_BUILD BASE_REVISION TRIAL_BUILD NEW_OUTPUT_DIR [shared-definitions|recursive-factor]" >&2
    exit 2
fi
base=$1
revision=$(git rev-parse --verify "$2^{commit}")
trial=$3
out=$4
suite=experiments/2026-12-11-cfra-architecture
case ${5:-functional-delta} in
    functional-delta)
        first=(jiaozi jsonpath avrora)
        rest=(atom airflow luindex xz xz_field_sensitive_alias django generations leela nab_field_sensitive_alias unigraph_1 gson arch unigraph_3 apache)
        profile=(jsonpath jiaozi)
        controls=(airflow generations leela luindex jiaozi jsonpath)
        ;;
    shared-definitions)
        first=(airflow django arch apache)
        rest=(atom luindex xz xz_field_sensitive_alias generations leela nab_field_sensitive_alias unigraph_1 gson avrora jiaozi jsonpath unigraph_3)
        profile=(arch apache)
        controls=(arch apache)
        ;;
    recursive-factor)
        first=(avrora luindex gson)
        rest=(jiaozi jsonpath atom airflow xz xz_field_sensitive_alias django generations leela nab_field_sensitive_alias unigraph_1 arch unigraph_3 apache)
        profile=(avrora gson)
        controls=(luindex avrora gson)
        ;;
    *) exit 2 ;;
esac
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
mkdir "$out"
echo "$revision" > "$out/base-source.txt"
mkdir "$out/base-src"
git archive "$revision" src/cfra | tar -xf - -C "$out/base-src"
sha256sum "$base/cfra" "$base/cuBool/cubool/libcubool.so" > "$out/base.sha256"
nvidia-smi > "$out/device.txt"
cmp "$base/cuBool/cubool/libcubool.so" src/cfra/build-gpu-cuda124/cuBool/cubool/libcubool.so
python3 "$suite/check-shared-right.py" "$base/cuBool/cubool/libcubool.so"
python3 scripts/check-gpu-mxm-boundaries.py "$base/cuBool/cubool/libcubool.so" "$out/base-mxm.json"
python3 scripts/check-edge-cases.py --gpu-build "$base" --out "$out/base-edge"

python3 - "$suite" "$trial" "$base" <<'PY'
from pathlib import Path
import runpy,sys,shutil,tempfile
suite,trial,base=map(Path,sys.argv[1:])
r=runpy.run_path(str(suite/'run-cfra.py'))
with tempfile.TemporaryDirectory() as work:
    binary=r['relink'](r['ROOT'],Path(work)/'trial',build=r['ROOT']/'src/cfra/build-gpu-cuda124')
    trial.mkdir()
    shutil.copy2(binary,trial/'cfra')
    shutil.copytree(base/'cuBool',trial/'cuBool')
PY
sha256sum "$trial/cfra" "$trial/cuBool/cubool/libcubool.so" > "$out/candidate.sha256"
python3 scripts/check-edge-cases.py --gpu-build "$trial" --out "$out/candidate-edge"
g++-13 -O3 -std=c++20 -Wall -Wextra "$suite/check-large-reference.cpp" -o "$out/check-large-reference"
sha256sum -c "$out/base.sha256"
sha256sum -c "$out/candidate.sha256"
diag=(--checkpoint "$base" --base-tree "$out/base-src" --trial "$trial")
python3 -u "$suite/check-${5:-functional-delta}.py" --out "$out/probe" > "$out/probe.jsonl"
python3 -u "$suite/run-shared-right-diagnostics.py" exact "${diag[@]}" --checker "$out/check-large-reference" --graphs "${first[@]}" --out "$out/exact-pairs" > "$out/exact-pairs.log"
pair=(--baseline "$base/cfra" --candidate "$trial/cfra")
python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/paired"
python3 "$suite/summarize-shared-right.py" "$out/paired/results.jsonl" --slow > "$out/repeat-graphs.txt"
read -r -a repeat < "$out/repeat-graphs.txt" || true
if (("${#repeat[@]}" > 0)); then
  python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/repeat" --graphs "${repeat[@]}"
fi
python3 -u "$suite/compare-unified-catalog.py" "${pair[@]}" --out "$out/control" --graphs "${controls[@]}"
python3 -u "$suite/run-shared-right-diagnostics.py" profile "${diag[@]}" --graphs "${profile[@]}" --out "$out/profile" > "$out/profile.log"
sha256sum -c "$out/base.sha256"
sha256sum -c "$out/candidate.sha256"
python3 -u "$suite/run-shared-right-diagnostics.py" exact "${diag[@]}" --checker "$out/check-large-reference" \
    --graphs "${rest[@]}" --out "$out/exact-rest" > "$out/exact-rest.log"

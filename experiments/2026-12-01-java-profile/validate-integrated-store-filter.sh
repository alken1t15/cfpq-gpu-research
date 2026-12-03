#!/usr/bin/env bash
set -euo pipefail

name=gpu-cfra-store-filter
relation_flag=--integrated-store-filter
catalog_flag=--store-filter
if [[ ${1:-} == --merge-metadata ]]; then
    name=gpu-cfra-integrated-merge-metadata
    catalog_flag=--integrated-merge-metadata
elif [[ ${1:-} == --all ]]; then
    name=gpu-cfra-all-filters
    relation_flag=--integrated-all-filters
    catalog_flag=--all-filters
elif [[ ${1:-} == --load ]]; then
    name=gpu-cfra-load-filter
    relation_flag=--integrated-load-filter
    catalog_flag=--load-filter
elif [[ ${1:-} == --both ]]; then
    name=gpu-cfra-both-store-filters
    relation_flag=--integrated-both-store-filters
    catalog_flag=--both-store-filters
fi
out="data/flpq-all/$name"
build="build/$name"
experiment=experiments/2026-12-01-java-profile
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock -n 9
mkdir "$out"
export CFRA_BUILD_DIR="$PWD/$build"
bash scripts/build-wsl-gpu.sh > "$out/build.log" 2>&1
python3 - "$out" "$build/cfra" "$build/cuBool/cubool/libcubool.so" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

out, *paths = sys.argv[1:]
hashes = {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in paths}
(Path(out) / "manifest.json").write_text(json.dumps({"builds": {"integrated": hashes}}, indent=2))
PY
python3 "$experiment/check-store-filter-mutability.py" "$build/cfra"
if [[ ${1:-} == --merge-metadata ]]; then
    library="$build/cuBool/cubool/libcubool.so"
    python3 "$experiment/check-large-mxm-duplicates.py" "$library" "$out/large-rows.json"
    python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu > "$out/mxm.log"
    python3 scripts/probe-matrix-primitives.py "$library" --gpu > "$out/primitives.log"
    python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/boundaries.json" > "$out/boundaries.log"
else
    python3 "$experiment/check-relations.py" "$out/relations" "$relation_flag"
fi
python3 scripts/check-gpu-flpq-data.py "$catalog_flag" --algo incremental \
    --timeout 1200 --case-list "$experiment/store-filter-cases.csv" --out "$out/catalog"
if [[ ${1:-} == --all ]]; then
    bash scripts/wsl-cpu-smoke.sh > "$out/cpu-smoke.log" 2>&1
    python3 "$experiment/check-store-filter-mutability.py" src/cfra/build-cpu-gcc13/cfra \
        | tee "$out/cpu-mutability.log"
    python3 "$experiment/check-relations.py" "$out/benchmark" --benchmark-all-filters
fi

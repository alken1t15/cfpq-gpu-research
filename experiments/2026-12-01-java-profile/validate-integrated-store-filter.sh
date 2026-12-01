#!/usr/bin/env bash
set -euo pipefail

out=data/flpq-all/gpu-cfra-store-filter
build=build/gpu-cfra-store-filter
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
python3 "$experiment/check-relations.py" "$out/relations" --integrated-store-filter
python3 scripts/check-gpu-flpq-data.py --store-filter --algo incremental \
    --timeout 1200 --case-list "$experiment/store-filter-cases.csv" --out "$out/catalog"

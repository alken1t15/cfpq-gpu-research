#!/usr/bin/env bash
set -euo pipefail
out=data/flpq-all/gpu-pack-count-meta-integrated
build=build/gpu-pack-count-meta-integrated
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock -n 9
test ! -e "$build"
mkdir "$out"
export CFRA_BUILD_DIR="$PWD/$build"
bash scripts/build-wsl-gpu.sh > "$out/build.log" 2>&1
library="$build/cuBool/cubool/libcubool.so"
python3 - "$out" "$build/cfra" "$library" <<'PY'
from pathlib import Path
import hashlib
import json
import sys
out, *paths = sys.argv[1:]
hashes = {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in paths}
(Path(out) / "manifest.json").write_text(json.dumps({"builds": {"integrated": hashes}}, indent=2))
PY
python3 scripts/check-cubool-mxm-pairs.py "$library" --gpu --collect-failures >"$out/mxm.log" 2>&1
python3 scripts/probe-matrix-primitives.py "$library" --gpu >"$out/primitives.log" 2>&1
python3 scripts/check-gpu-mxm-boundaries.py "$library" "$out/boundaries.json" >"$out/boundaries.log" 2>&1
echo "Matrix regressions passed"
python3 scripts/check-gpu-flpq-data.py --pack-count-meta integrated --algo incremental \
    --timeout 1200 --case-list data/flpq-all/pack-count-meta-catalog/cases.csv --out "$out/catalog"

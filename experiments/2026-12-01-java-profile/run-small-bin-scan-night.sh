#!/usr/bin/env bash
set -euo pipefail

experiment=experiments/2026-12-01-java-profile
bash "$experiment/validate-large-row-fix.sh" gpu-mxm-small-bin-scan
flock -w 5400 data/flpq-all/overnight-count-host-bins.lock \
    python3 "$experiment/check-relations.py" data/flpq-all/small-bin-scan-relations --small-bin-scan
python3 - <<'PY'
import hashlib
import json
from pathlib import Path

build = Path("build/gpu-mxm-small-bin-scan")
paths = (build / "cfra", build / "cuBool/cubool/libcubool.so")
hashes = {path.as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
report = Path("data/flpq-all/gpu-mxm-small-bin-scan")
(report / "manifest.json").write_text(json.dumps({"builds": {"integrated": hashes}}, indent=2))
PY
flock -w 5400 data/flpq-all/overnight-count-host-bins.lock \
    python3 scripts/check-gpu-flpq-data.py --small-bin-scan --algo incremental \
    --timeout 1200 --case-list "$experiment/store-filter-cases.csv" \
    --out data/flpq-all/small-bin-scan-catalog

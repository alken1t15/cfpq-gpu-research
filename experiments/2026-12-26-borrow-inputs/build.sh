#!/usr/bin/env bash
# Recompile CFRA only, pinning the CUDA library and unaffected CMake objects.
set -euo pipefail
base=${1:-build/cuda050}
dest=${2:-build/borrow052}
test -x "$base/cfra"
test ! -e "$dest"
mkdir -p "$dest/cuBool/cubool"
cp "$base/cuBool/cubool/libcubool.so" "$dest/cuBool/cubool/"
python3 - "$base" "$dest" <<'PY'
from pathlib import Path
import runpy
import shutil
import sys
import tempfile

base, dest = map(lambda path: Path(path).resolve(), sys.argv[1:])
relink = runpy.run_path("experiments/2026-12-11-cfra-architecture/run-cfra.py")["relink"]
for diagnostic, name in [(False, "cfra"), (True, "cfra-pairs")]:
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        binary = relink(Path.cwd(), Path(temp) / "bin", diagnostic=diagnostic, build=base)
        shutil.copy2(binary, dest / name)
PY
sha256sum "$dest/cfra" "$dest/cfra-pairs" "$dest/cuBool/cubool/libcubool.so"

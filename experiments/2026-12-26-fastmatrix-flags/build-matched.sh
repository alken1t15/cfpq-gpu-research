#!/usr/bin/env bash
# Run in the project root with the reference build at build/cuda047.
set -euo pipefail
test -x build/cuda047/cfra
test -x build/cuda047/cfra-pairs
test ! -e build/fast048
set -e
mkdir -p build/fast048/cuBool/cubool
cp build/cuda047/cuBool/cubool/libcubool.so build/fast048/cuBool/cubool/
python3 - <<'PY'
from pathlib import Path
import runpy,tempfile
relink=runpy.run_path('experiments/2026-12-11-cfra-architecture/run-cfra.py')['relink']
for diagnostic,name in [(False,'cfra'),(True,'cfra-pairs')]:
 with tempfile.TemporaryDirectory() as temp:
  import shutil
  shutil.copy2(relink(Path.cwd(), Path(temp)/'bin',diagnostic=diagnostic, build=Path('build/cuda047').resolve()),Path('build/fast048')/name)
PY

#!/usr/bin/env bash
# Replace exactly one cuBool translation unit in an existing isolated link command.
set -euo pipefail
dir=$(realpath "$1/new")
base=$(realpath "$2/new")
case "$3" in
  instance) unit=cuda_instance ;;
  mxm) unit=cuda_matrix_multiply ;;
  diff) unit=cuda_matrix_ewisemult_inverted ;;
  *) exit 2 ;;
esac
cd src/cfra/build-gpu-cuda124/cuBool/cubool
obj=CMakeFiles/cubool.dir/sources/cuda/$unit.cu.o
python3 - "$base" "$dir" "$3" <<'PY'
from pathlib import Path
import sys
base, dest = map(Path, sys.argv[1:3])
name = sys.argv[3] + ".o"
line = (base / "link.sh").read_text()
lib = " -o " + str(base / "libcubool.so") + " "
objects = [x for x in line.split() if x.endswith("/" + name)]
if line.count(lib) != 1 or len(objects) != 1:
    raise ValueError("Unexpected base link command")
line = line.replace(lib, " -o " + str(dest / "libcubool.so") + " ")
(dest / "link.sh").write_text(line.replace(objects[0], str(dest / name)))
PY
{
  echo 'include CMakeFiles/cubool.dir/flags.make'
  echo 'all:'
  grep "nvcc.*$unit.cu.o " CMakeFiles/cubool.dir/build.make | sed "s|$obj|$dir/$3.o|g"
} > "$dir/build.mk"
make -f "$dir/build.mk"
bash "$dir/link.sh"
sha256sum "$dir/libcubool.so"

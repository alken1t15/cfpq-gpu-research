#!/usr/bin/env bash
# Reuse every object except cuda_instance from the measured afcc3509 library.
set -euo pipefail
dir=$(realpath "$1/new")
base=$(realpath "$2/new")
cd src/cfra/build-gpu-cuda124/cuBool/cubool
obj=CMakeFiles/cubool.dir/sources/cuda/cuda_instance.cu.o
sed -e "s| -o $base/libcubool.so | -o $dir/libcubool.so |" -e "s|$obj |$dir/instance.o |" "$base/link.sh" >"$dir/link.sh"
grep -qF " -o $dir/libcubool.so " "$dir/link.sh"
grep -qF " $dir/instance.o " "$dir/link.sh"
{
  echo 'include CMakeFiles/cubool.dir/flags.make'
  echo 'all:'
  grep 'nvcc.*cuda_instance.cu.o ' CMakeFiles/cubool.dir/build.make | sed "s|$obj|$dir/instance.o|g"
} > "$dir/instance.mk"
make -f "$dir/instance.mk"
bash "$dir/link.sh"
sha256sum "$dir/libcubool.so"

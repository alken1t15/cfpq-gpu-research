#!/usr/bin/env bash
# Reuse the frozen CMake objects and the bitmap multiply object from the previous series.
set -euo pipefail
w=$(realpath "$1")
b=$(realpath "$2")
mode=$3
test "$mode" = probe || test "$mode" = new
dir=$w/$mode
mkdir -p "$dir"
source_dir=$PWD/src/cfra/cuBool/cubool/sources/cuda
if [ "$mode" = probe ]; then
  mkdir -p "$dir/cuda/kernels"
  python3 - "$source_dir" "$dir" <<'PY'
from pathlib import Path
import sys
src, dest = map(Path, sys.argv[1:])
header = (src / "kernels/spmerge.cuh").read_text()
anchor = "                constexpr unsigned rowsPerBlock = blockSize / lanesPerRow;"
assert header.count(anchor) == 1
body = """
                auto it = thrust::make_counting_iterator<IndexType>(0);
                auto touched = thrust::count_if(thrust::device, it, it + rows,
                    [=] __device__(IndexType i) { return bOffsets[i] != bOffsets[i + 1]; });
                auto both = thrust::count_if(thrust::device, it, it + rows,
                    [=] __device__(IndexType i) {
                        return aOffsets[i] != aOffsets[i + 1] && bOffsets[i] != bOffsets[i + 1];
                    });
                fprintf(stderr, "UNION %u %u %u %u %u\\n", rows, a.m_vals, b.m_vals,
                        unsigned(touched), unsigned(both));
"""
(dest / "cuda/kernels/spmerge.cuh").write_text("#include <thrust/count.h>\n" + header.replace(anchor, body + anchor))
PY
fi
cd src/cfra/build-gpu-cuda124/cuBool/cubool
obj=CMakeFiles/cubool.dir/sources/cuda/cuda_matrix_ewiseadd.cu.o
sed -e "s| -o $b/new/libcubool.so | -o $dir/libcubool.so |" -e "s|$obj |$dir/add.o |" "$b/link.sh" >"$dir/link.sh"
grep -qF " -o $dir/libcubool.so " "$dir/link.sh"
grep -qF " $dir/add.o " "$dir/link.sh"
{
  echo 'include CMakeFiles/cubool.dir/flags.make'
  echo 'all:'
  grep 'nvcc.*cuda_matrix_ewiseadd.cu.o ' CMakeFiles/cubool.dir/build.make | sed "s|$obj|$dir/add.o|g;s|nvcc |nvcc -I$dir |"
} > "$dir/add.mk"
make -f "$dir/add.mk"
bash "$dir/link.sh"
sha256sum "$dir/libcubool.so"

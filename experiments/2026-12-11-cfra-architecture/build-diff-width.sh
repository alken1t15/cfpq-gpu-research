#!/usr/bin/env bash
# Reuse the exact object set from the previous width experiment.
set -euo pipefail
w=$(realpath "$1")
base=$(realpath "$2")
mode=$3
test "$mode" = stats || test "$mode" = new
dir=$w/$mode
mkdir -p "$dir"
if [ "$mode" = stats ]; then
  mkdir -p "$dir/cuda/kernels"
  python3 - src/cfra/cuBool/cubool/sources/cuda/kernels/spewisemultinverted.cuh "$dir/cuda/kernels" <<'PY'
from pathlib import Path
import sys
src, dest = map(Path, sys.argv[1:])
header = src.read_text()
anchor = "                const auto* bOffsets = thrust::raw_pointer_cast(b.m_row_index.data());"
assert header.count(anchor) == 1
body = """
                IndexType wide = 0, searched = 0;
                if (!Fill) {
                    auto it = thrust::make_counting_iterator<IndexType>(0);
                    wide = thrust::transform_reduce(thrust::device, it, it + rows,
                        [=] __device__(IndexType i) {
                            auto n = aOffsets[i+1] - aOffsets[i];
                            return n >= 32 ? n : 0u;
                        }, 0u, thrust::plus<unsigned>());
                    searched = thrust::transform_reduce(thrust::device, it, it + rows,
                        [=] __device__(IndexType i) {
                            return bOffsets[i+1] != bOffsets[i] ? aOffsets[i+1] - aOffsets[i] : 0u;
                        }, 0u, thrust::plus<unsigned>());
                }
                fprintf(stderr, "DIFF %u %u %u %u %u %u %u\\n", rows, a.m_vals, b.m_vals,
                        unsigned(Fill), unsigned(CountRemoved), wide, searched);
"""
(dest / src.name).write_text("#include <thrust/execution_policy.h>\n#include <thrust/transform_reduce.h>\n#include <thrust/iterator/counting_iterator.h>\n" + header.replace(anchor,anchor+body))
PY
fi
cd src/cfra/build-gpu-cuda124/cuBool/cubool
obj=CMakeFiles/cubool.dir/sources/cuda/cuda_matrix_ewisemult_inverted.cu.o
sed -e "s| -o $base/new/libcubool.so | -o $dir/libcubool.so |" -e "s|$obj |$dir/diff.o |" "$base/new/link.sh" >"$dir/link.sh"
grep -qF " -o $dir/libcubool.so " "$dir/link.sh"
grep -qF " $dir/diff.o " "$dir/link.sh"
{
  echo 'include CMakeFiles/cubool.dir/flags.make'
  echo 'all:'
  grep 'nvcc.*cuda_matrix_ewisemult_inverted.cu.o ' CMakeFiles/cubool.dir/build.make | sed "s|$obj|$dir/diff.o|g;s|nvcc |nvcc -I$dir |"
} > "$dir/diff.mk"
make -f "$dir/diff.mk"
bash "$dir/link.sh"
sha256sum "$dir/libcubool.so"

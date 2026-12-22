#!/usr/bin/env bash
# Reuse the frozen CMake objects and the bitmap multiply object from the previous series.
set -euo pipefail
w=$(realpath "$1")
b=$(realpath "$2")
mode=$3
test "$mode" = probe || test "$mode" = new || test "$mode" = stats
dir=$w/$mode
mkdir -p "$dir"
source_dir=$PWD/src/cfra/cuBool/cubool/sources/cuda
if [ "$mode" = probe ] || [ "$mode" = stats ]; then
  mkdir -p "$dir/cuda/kernels"
  python3 - "$source_dir" "$dir" <<'PY'
from pathlib import Path
import sys
src, dest = map(Path, sys.argv[1:])
header = (src / "kernels/spmerge.cuh").read_text()
anchor = "                const auto* bCols = thrust::raw_pointer_cast(b.m_col_index.data());"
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
if dest.name == "stats":
    body = """
                auto it = thrust::make_counting_iterator<IndexType>(0);
                auto unchanged = thrust::transform_reduce(thrust::device, it, it + rows,
                    [=] __device__(IndexType i) {
                        return bOffsets[i] == bOffsets[i+1] ? aOffsets[i+1] - aOffsets[i] : 0u;
                    }, 0u, thrust::plus<unsigned>());
                auto wide = thrust::transform_reduce(thrust::device, it, it + rows,
                    [=] __device__(IndexType i) {
                        auto len = (aOffsets[i+1] - aOffsets[i]) + (bOffsets[i+1] - bOffsets[i]);
                        return len >= 32 ? len : 0u;
                    }, 0u, thrust::plus<unsigned>());
                fprintf(stderr, "WIDTH %u %u %u %u %u\\n", rows, a.m_vals, b.m_vals, unchanged, wide);
"""
    header = "#include <thrust/transform_reduce.h>\n" + header
(dest / "cuda/kernels/spmerge.cuh").write_text("#include <thrust/count.h>\n" + header.replace(anchor, anchor + body))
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

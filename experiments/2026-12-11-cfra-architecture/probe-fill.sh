#!/usr/bin/env bash
# Collect per-call diagnostics on the release code without changing timed objects.
set -euo pipefail
w=$(realpath "$1")
base=$(realpath "$2/new")
dir=$w/probe
src=src/cfra/cuBool/cubool/sources/cuda/kernels/spewisemultinverted.cuh
mkdir -p "$dir/cuda/kernels"
python3 - "$src" "$dir/cuda/kernels" "$base" "$dir" <<'PY'
from pathlib import Path
import sys
src, dest, base, out = map(Path, sys.argv[1:])
header = src.read_text()
anchor = "                auto* outOffsets = thrust::raw_pointer_cast(offsets.data());"
if header.count(anchor) != 1:
    raise ValueError("Unexpected difference header")
body = """
                if (Fill) {
                    const auto it = thrust::make_counting_iterator<IndexType>(0);
                    const auto n = thrust::transform_reduce(thrust::device, it, it + rows,
                        [=] __device__(IndexType i) {
                            const auto size = aOffsets[i+1] - aOffsets[i];
                            const auto keep = outOffsets[i+1] - outOffsets[i];
                            if (bOffsets[i] == bOffsets[i+1])
                                return 0ull;
                            return keep == 0 ? (size * (1ull << 32)) : (keep == size ? size * 1ull : 0ull);
                        }, 0ull, thrust::plus<unsigned long long>());
                    const auto searched = thrust::transform_reduce(thrust::device, it, it + rows,
                        [=] __device__(IndexType i) {
                            return bOffsets[i] == bOffsets[i+1] ? 0u : aOffsets[i+1] - aOffsets[i];
                        }, 0u, thrust::plus<IndexType>());
                    fprintf(stderr, "FILL %u %u %u %u %u %u %u\\n", rows, a.m_vals, b.m_vals,
                            lanesPerRow, searched, unsigned(n >> 32), unsigned(n));
                }
"""
includes = "#include <thrust/execution_policy.h>\n#include <thrust/transform_reduce.h>\n#include <thrust/iterator/counting_iterator.h>\n"
(dest / src.name).write_text(includes + header.replace(anchor, anchor+body))
line = (base / "link.sh").read_text()
obj, = [x for x in line.split() if x.endswith("/diff.o")]
lib = " -o " + str(base / "libcubool.so") + " "
if line.count(lib) != 1:
    raise ValueError("Unexpected linker invocation")
(out / "link.sh").write_text(line.replace(obj, str(out / "diff.o")).replace(lib, " -o " + str(out / "libcubool.so") + " "))
PY
(
  cd src/cfra/build-gpu-cuda124/cuBool/cubool
  obj=CMakeFiles/cubool.dir/sources/cuda/cuda_matrix_ewisemult_inverted.cu.o
  {
    echo 'include CMakeFiles/cubool.dir/flags.make'
    echo 'all:'
    grep 'nvcc.*cuda_matrix_ewisemult_inverted.cu.o ' CMakeFiles/cubool.dir/build.make | sed "s|$obj|$dir/diff.o|g;s|nvcc |nvcc -I$dir |"
  } > "$dir/diff.mk"
  make -f "$dir/diff.mk"
  bash "$dir/link.sh"
)
sha256sum "$dir/libcubool.so" "$dir/diff.o" "$src"
env -u LD_PRELOAD LD_LIBRARY_PATH="$dir" ldd "$w/cfra" | grep -F "libcubool.so => $dir/libcubool.so "
for graph in jackson jython apache arch tradebeans junit5 gson x264 nab pandas; do
  IFS=, read -r edges rules expected < "$w/inputs/$graph/cfg/$graph/case.csv"
  expected=${expected%$'\r'}
  env -u LD_PRELOAD -u CFRA_PAIRS LD_LIBRARY_PATH="$dir" OMP_NUM_THREADS=4 \
    timeout 300 "$w/cfra" --graph "$edges" --grammar "$rules" --cfg-bench-input --algo incremental --solver-time \
    > "$dir/$graph.out" 2> "$dir/$graph.err"
  grep -E "#SEdges: $expected([[:space:]]|$)" "$dir/$graph.out"
done

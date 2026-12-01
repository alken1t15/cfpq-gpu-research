"""Build an isolated cuBool candidate packing metadata with baseline zeroing."""
import hashlib
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SOURCE = ROOT / "src/cfra/cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h"
SOURCE_ROOT = ROOT / "build/gpu-pack-count-meta-memset-src"
SOURCE = SOURCE_ROOT / "cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h"
BUILD = ROOT / "build/gpu-pack-count-meta-memset-isolated"
SOURCE_COMMIT = "2aa5641f217f9a4f1baff8c20e5a7ccb04f15794"
FILL_NZ = SOURCE_ROOT / "cuBool/deps/nsparse-um/include/nsparse/detail/fill_nz.h"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original_sha = sha256(ORIGINAL_SOURCE)
    if not SOURCE_ROOT.exists():
        shutil.copytree(ROOT / "src/cfra", SOURCE_ROOT,
                        ignore=shutil.ignore_patterns("build", "build-*", ".git"))
    # Current HEAD includes an unrelated fill_nz host-vector change. Restore
    # the exact source used by the already verified baseline build first.
    baseline_fill_nz = subprocess.check_output(
        ["git", "show", f"{SOURCE_COMMIT}:src/cfra/cuBool/deps/nsparse-um/include/nsparse/detail/fill_nz.h"],
        cwd=ROOT)
    FILL_NZ.write_bytes(baseline_fill_nz)
    shutil.copyfile(ORIGINAL_SOURCE, SOURCE)
    if sha256(SOURCE) != original_sha:
        raise RuntimeError("The candidate source copy does not match the current baseline")
    code = SOURCE.read_text()
    replacements = (
        ("    util::resize_and_fill_zeros(bin_size, bin_count);\n"
         "    bin_offset.resize(bin_count);",
         "    bin_metadata.resize(2 * bin_count);\n"
         "    auto bin_size = bin_metadata.data();\n"
         "    auto bin_offset = bin_size + bin_count;\n"
         "    cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);"),
        ("row_per_bin = bin_size.data()", "row_per_bin = bin_size"),
        ("    thrust::exclusive_scan(bin_size.begin(), bin_size.end(), bin_offset.begin());\n\n"
         "    util::fill_zeros(bin_size, bin_count);",
         "    thrust::exclusive_scan(bin_size, bin_size + bin_count, bin_offset);\n\n"
         "    cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);"),
        ("bin_offset = bin_offset.data(),\n"
         "                      bin_size = bin_size.data(),",
         "bin_offset, bin_size,"),
        ("    const thrust::host_vector<index_type> host_bin_offset = bin_offset;\n"
         "    const thrust::host_vector<index_type> host_bin_size = bin_size;",
         "    const thrust::host_vector<index_type> host_metadata = bin_metadata;\n"
         "    const thrust::host_vector<index_type> host_bin_size(\n"
         "        host_metadata.begin(), host_metadata.begin() + bin_count);\n"
         "    const thrust::host_vector<index_type> host_bin_offset(\n"
         "        host_metadata.begin() + bin_count, host_metadata.end());"),
        ("  container_t<index_type> bin_size;\n"
         "  container_t<index_type> bin_offset;",
         "  container_t<index_type> bin_metadata;"),
    )
    for old, new in replacements:
        if code.count(old) != 1:
            raise RuntimeError(f"Expected exactly one occurrence of: {old[:80]!r}")
        code = code.replace(old, new)
    if "bin_size.get()" not in code or "bin_offset[bin]" not in code:
        raise RuntimeError("Device pointer accessors changed unexpectedly")
    SOURCE.write_text(code)
    configure = [
        "cmake", "-S", str(SOURCE_ROOT), "-B", str(BUILD),
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_COMPILER=gcc-13",
        "-DCMAKE_CXX_COMPILER=g++-13",
        "-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc",
        "-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11",
        "-DCMAKE_CUDA_ARCHITECTURES=86",
        "-DCUBOOL_WITH_CUDA=ON", "-DCUBOOL_WITH_SEQUENTIAL=OFF",
        "-DCUBOOL_BUILD_TESTS=OFF", "-DCUBOOL_COPY_TO_PY_PACKAGE=OFF",
    ]
    subprocess.run(configure, cwd=ROOT, timeout=120, check=True)
    subprocess.run(["cmake", "--build", str(BUILD), "-j2"],
                   cwd=ROOT, timeout=360, check=True)
    if sha256(ORIGINAL_SOURCE) != original_sha:
        raise RuntimeError("The baseline source changed during the isolated candidate build")
    print("baseline_header_sha256=" + original_sha)
    print("candidate_header_sha256=" + sha256(SOURCE))
    for relative in ("cfra", "cuBool/cubool/libcubool.so"):
        print(relative + "_sha256=" + sha256(BUILD / relative))


if __name__ == "__main__":
    main()

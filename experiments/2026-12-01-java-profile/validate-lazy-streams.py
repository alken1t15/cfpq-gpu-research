"""Build a matched CUDA pair, check matrix operations, and compare graph relations."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
out = root / "data/flpq-all"
report = out / "lazy-streams-build"
header = Path("cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h")
baseline = subprocess.check_output(["git", "rev-parse", "97fd1f6"], cwd=root, text=True).strip()
sha256 = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))["sha256"]
report.mkdir()
archive = subprocess.check_output(["git", "archive", baseline, "src/cfra"], cwd=root)
args = [
    "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_COMPILER=gcc-13", "-DCMAKE_CXX_COMPILER=g++-13",
    "-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc",
    "-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11", "-DCMAKE_CUDA_ARCHITECTURES=86",
    "-DCUBOOL_WITH_CUDA=ON", "-DCUBOOL_WITH_SEQUENTIAL=OFF",
    "-DCUBOOL_BUILD_TESTS=OFF", "-DCUBOOL_COPY_TO_PY_PACKAGE=OFF",
]
builds, headers = {}, {}
for variant in ("baseline", "trial"):
    build = root / f"build/gpu-lazy-streams-{variant}"
    source = build.with_name(build.name + "-src")
    source.mkdir()
    subprocess.run(["tar", "-xf", "-", "--strip-components=2", "-C", source],
                   input=archive, check=True)
    if variant == "trial":
        shutil.copyfile(root / "src/cfra" / header, source / header)
    headers[variant] = sha256(source / header)
    subprocess.run(["cmake", "-S", source, "-B", build, *args], check=True, timeout=180)
    subprocess.run(["cmake", "--build", build, "-j2"], check=True, timeout=900)
    library = build / "cuBool/cubool/libcubool.so"
    builds[variant] = {str(path.relative_to(root)): sha256(path) for path in (build / "cfra", library)}
    for script, extra in (
        ("check-cubool-mxm-pairs.py", ["--gpu"]),
        ("probe-matrix-primitives.py", ["--gpu"]),
        ("check-gpu-mxm-boundaries.py", [str(report / f"{variant}-boundaries.json")]),
    ):
        subprocess.run([sys.executable, root / "scripts" / script, library, *extra],
                       check=True, timeout=300)
(report / "manifest.json").write_text(json.dumps({
    "source_commit": baseline, "headers": headers, "builds": builds, "cmake_args": args,
}, indent=2))
subprocess.run([sys.executable, Path(__file__).with_name("check-relations.py"),
                out / "lazy-streams-relations", "--lazy-streams"], check=True)

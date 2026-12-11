"""Relink one CUDA primitive against the pinned, ABI-compatible cuBool objects."""

import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/gpu-name-push-support/cuBool/cubool"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("primitive", choices=("transpose", "multiply", "extract-axis", "ewisemult_inverted"))
    parser.add_argument("--core-only", action="store_true", help="Keep the original transpose kernel")
    parser.add_argument("--baseline-dir", type=Path, default=BASE)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    baseline = args.baseline_dir.resolve(strict=True)
    original = baseline / "libcubool.so"
    if sha256(original) not in {
        "7e9e2bbff9c5198edd046fe94804a5b7c622d4d26cc5eed64a4bd00cebfb1c02",
        "90d57d55e335e37b3d466be6c4914e40b0d288d15a1f427d95a23c816d1906af",
        "dba4dd2ed2fb0398b76d1b8343d3d8f0f767784ae64e72a71c8d83ab9c9c55a6",
    }:
        raise ValueError("Unexpected baseline cuBool")
    out.mkdir()
    cu_bool = ROOT / "src/cfra/cuBool"
    flags = []
    for line in (baseline / "CMakeFiles/cubool.dir/flags.make").read_text().splitlines():
        if line.startswith(("CUDA_DEFINES =", "CUDA_INCLUDES =", "CUDA_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    flags = ["-I" + str(cu_bool / flag.rsplit("/cuBool/", 1)[1])
             if flag.startswith("-I") and "/cuBool/" in flag else flag for flag in flags]
    relative = ("sources/cuda/cuda_vector.cu" if args.primitive == "extract-axis"
                else f"sources/cuda/cuda_matrix_{args.primitive}.cu")
    source = cu_bool / "cubool" / relative
    obj = out / f"{args.primitive}.o"
    compile_cmd = ["/usr/local/cuda-12.4/bin/nvcc", "-forward-unknown-to-host-compiler", "-ccbin=/usr/bin/g++-11",
                   *flags, "-x", "cu", "-c", str(source), "-o", str(obj)]
    link_cmd = shlex.split((baseline / "CMakeFiles/cubool.dir/link.txt").read_text())
    commands = []
    if args.primitive in ("transpose", "extract-axis"):
        core_name = "matrix" if args.primitive == "transpose" else "vector"
        core = cu_bool / f"cubool/sources/core/{core_name}.cpp"
        core_object = out / f"{core_name}.o"
        core_flags = []
        for line in (baseline / "CMakeFiles/cubool.dir/flags.make").read_text().splitlines():
            if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
                core_flags.extend(shlex.split(line.split("=", 1)[1]))
        core_flags = ["-I" + str(cu_bool / flag.rsplit("/cuBool/", 1)[1])
                      if flag.startswith("-I") and "/cuBool/" in flag else flag for flag in core_flags]
        commands.append([link_cmd[0], *core_flags, "-c", str(core), "-o", str(core_object)])
        link_cmd[link_cmd.index(f"CMakeFiles/cubool.dir/sources/core/{core_name}.cpp.o")] = str(core_object)
    if not args.core_only:
        commands.append(compile_cmd)
        link_cmd[link_cmd.index(f"CMakeFiles/cubool.dir/{relative}.o")] = str(obj)
    for command in commands:
        subprocess.run(command, cwd=baseline, check=True, timeout=180)
    library = out / "libcubool.so"
    link_cmd[link_cmd.index("-o") + 1] = str(library)
    subprocess.run(link_cmd, cwd=baseline, check=True, timeout=180)
    (out / "manifest.json").write_text(json.dumps({
        "baseline": sha256(original), "candidate": sha256(library), "source": sha256(source),
        "compile": commands, "link": link_cmd,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()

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
    parser.add_argument("primitive", choices=("transpose", "multiply", "empty-csr"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    original = BASE / "libcubool.so"
    if sha256(original) != "7e9e2bbff9c5198edd046fe94804a5b7c622d4d26cc5eed64a4bd00cebfb1c02":
        raise ValueError("Unexpected baseline cuBool")
    out.mkdir()
    cu_bool = ROOT / "src/cfra/cuBool"
    flags = []
    for line in (BASE / "CMakeFiles/cubool.dir/flags.make").read_text().splitlines():
        if line.startswith(("CUDA_DEFINES =", "CUDA_INCLUDES =", "CUDA_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    flags = ["-I" + str(cu_bool / flag.rsplit("/cuBool/", 1)[1])
             if flag.startswith("-I") and "/cuBool/" in flag else flag for flag in flags]
    filename = "cuda_matrix.cu" if args.primitive == "empty-csr" else f"cuda_matrix_{args.primitive}.cu"
    relative = f"sources/cuda/{filename}"
    source = cu_bool / "cubool" / relative
    obj = out / f"{args.primitive}.o"
    compile_cmd = ["/usr/local/cuda-12.4/bin/nvcc", "-forward-unknown-to-host-compiler", "-ccbin=/usr/bin/g++-11",
                   *flags, "-x", "cu", "-c", str(source), "-o", str(obj)]
    subprocess.run(compile_cmd, cwd=BASE, check=True, timeout=180)
    link_cmd = shlex.split((BASE / "CMakeFiles/cubool.dir/link.txt").read_text())
    link_cmd[link_cmd.index(f"CMakeFiles/cubool.dir/{relative}.o")] = str(obj)
    library = out / "libcubool.so"
    link_cmd[link_cmd.index("-o") + 1] = str(library)
    subprocess.run(link_cmd, cwd=BASE, check=True, timeout=180)
    (out / "manifest.json").write_text(json.dumps({
        "baseline": sha256(original), "candidate": sha256(library), "source": sha256(source),
        "compile": compile_cmd, "link": link_cmd,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()

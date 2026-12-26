#!/usr/bin/env python3
"""Package a relocatable CUDA build and generate the pinned installer manifest."""
import argparse
import gzip
import io
import json
from pathlib import Path
import tarfile

from flpq_runtime import LIBRARY, ROOT, sha

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--tag", required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
archive = args.out / (args.tag + "-linux-x86_64.tar.gz")
files = {name: args.build / name for name in ("cfra", "cfra-pairs", str(LIBRARY))}
hashes = {k: sha(v) for k, v in files.items()}
files["LICENSE-CFRA"] = ROOT / "src/cfra/LICENSE"
files["LICENSE-cuBool"] = ROOT / "src/cfra/cuBool/LICENSE.md"
contents = {key: file.read_bytes() for key, file in files.items()}
contents["SHA256SUMS"] = "".join(f"{h}  {p}\n" for p, h in hashes.items()).encode()
contents["README.txt"] = b"""CFRA + cuBool, CUDA 12.4, sm_86, Linux x86_64
Keep the directory layout. Check with sha256sum -c SHA256SUMS.
Use cfra for measurements and cfra-pairs only to export CFRA_PAIRS.
From the research repository (after installing CFG_bench):
python3 scripts/run-flpq.py benchmark --graph atom --gpu-build /path/to/this/directory --gpu-options all,middle --out data/run-01
Standalone:
./cfra --algo incremental --gpu-options all,middle --solver-time --cfg-bench-input --graph graph.g --grammar grammar.cnf
"""
with archive.open("xb") as dst, gzip.GzipFile(filename="", fileobj=dst, mode="wb", mtime=0) as zipped:
    with tarfile.open(fileobj=zipped, mode="w") as tar:
        for name, blob in contents.items():
            info = tarfile.TarInfo(f"{args.tag}/{name}")
            info.mode = 0o755 if name.startswith("cfra") else 0o644
            info.size = len(blob)
            tar.addfile(info, io.BytesIO(blob))
digest = sha(archive)
archive.with_suffix(".gz.sha256").write_text(f"{digest}  {archive.name}\n")
manifest = dict(tag=args.tag, archive=archive.name, archive_sha256=digest, sha256=hashes)
(args.out / "cuda-release.json").write_text(json.dumps(manifest, indent=2) + "\n")
print(archive, digest)

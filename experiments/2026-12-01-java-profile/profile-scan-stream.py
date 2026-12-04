"""Profile the two cuBool scan synchronization variants on Avrora."""
import csv
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
out = Path(sys.argv[1]).resolve()
out.mkdir()
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
graph_name, query = "avrora", "java_points_to.cnf"
reference = json.loads((data / "mxm-reuse-bins-relations/manifest.json").read_text())
runner["verify_hashes"](reference["builds"]["trial"])

for variant, build_name in (("baseline", "gpu-mxm-reuse-bins"), ("trial", "gpu-mxm-scan-stream")):
    build = root / "build" / build_name
    binary, library = build / "cfra", build / "cuBool/cubool/libcubool.so"
    env = dict(os.environ, LD_LIBRARY_PATH=str(library.parent))
    env.pop("LD_PRELOAD", None)
    prefix = out / variant
    with TemporaryDirectory() as work:
        graph, grammars = runner["prepare"](
            data / "6.0.0/graph/avrora.tar.gz", graph_name, {query}, Path(work))
        command = [
            "nsys", "profile", "--trace=cuda", "--sample=none", "--cpuctxsw=none",
            f"--output={prefix}", str(binary), "--graph", str(graph),
            "--grammar", str(grammars[query]), "--algo", "incremental",
        ]
        prefix.with_suffix(".json").write_text(json.dumps({
            "command": command,
            "sha256": {str(path.relative_to(root)): runner["sha256"](path)
                       for path in (binary, library)},
            "inputs": {path.name: runner["sha256"](path)
                       for path in (graph, grammars[query])},
        }, indent=2))
        with prefix.with_suffix(".stdout").open("w") as stdout, prefix.with_suffix(".stderr").open("w") as stderr:
            subprocess.run(command, env=env, stdout=stdout, stderr=stderr, timeout=1200, check=True)
    if "#SEdges: 21532" not in prefix.with_suffix(".stdout").read_text().splitlines():
        raise RuntimeError(f"Unexpected Avrora answer in {variant}")
    subprocess.run(
        ["nsys", "stats", "--report", "cuda_api_sum", "--format", "csv",
         f"--output={prefix}", str(prefix.with_suffix(".nsys-rep"))],
        timeout=1200, check=True,
    )
    csv_path = prefix.with_name(prefix.name + "_cuda_api_sum.csv")
    with csv_path.open(newline="") as stats:
        for row in csv.DictReader(stats):
            if row["Name"].startswith(("cudaDeviceSynchronize", "cudaStreamSynchronize")):
                print(variant, row["Name"], row["Num Calls"], row["Total Time (ns)"], flush=True)

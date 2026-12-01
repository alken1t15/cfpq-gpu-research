"""Capture matched baseline CUDA trace for packed count_nz comparison."""
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/flpq-all"
BUILD = ROOT / "build/gpu-fill-host-bins"
OUT = DATA / "gpu-pack-count-meta-baseline-source-profile-luindex-baseline"
GRAPH = "luindex"
QUERY = "java_points_to.cnf"
EXPECTED = 9677


def sha256(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    importer = runpy.run_path(str(ROOT / "scripts/check-gpu-flpq-data.py"))
    importer["verify_build"]()
    build_manifest = json.loads((DATA / "gpu-pack-count-meta-baseline-source-luindex-runs/manifest.json").read_text())
    baseline_hashes = build_manifest["builds"]["baseline"]
    for relative, expected in baseline_hashes.items():
        if sha256(ROOT / relative) != expected:
            raise RuntimeError(f"Candidate build hash changed: {relative}")
    baseline = json.loads((DATA / "gpu-fill-host-bins/manifest.json").read_text())["builds"]["trial"]
    for relative, expected in baseline.items():
        if sha256(ROOT / relative) != expected:
            raise RuntimeError(f"Baseline build hash changed: {relative}")
    baseline_lib = BUILD / "cuBool/cubool/libcubool.so"
    baseline_binary = BUILD / "cfra"
    env = dict(os.environ, LD_LIBRARY_PATH=str(baseline_lib.parent))
    env.pop("LD_PRELOAD", None)
    dependencies = subprocess.check_output(["ldd", str(baseline_binary)], env=env, text=True)
    if not any(line.split()[:3] == ["libcubool.so", "=>", str(baseline_lib)]
               for line in dependencies.splitlines()):
        raise RuntimeError(f"Unexpected baseline library: {dependencies}")
    input_reference = json.loads((DATA / "airflow-luindex-night/gpu-luindex/manifest.json").read_text())["inputs"]
    OUT.mkdir()
    with TemporaryDirectory() as scratch:
        graph, grammars = importer["prepare"](DATA / "6.0.0/graph/luindex.tar.gz", GRAPH,
                                               {QUERY}, Path(scratch))
        actual = {"graph.txt": sha256(graph), QUERY: sha256(grammars[QUERY])}
        if actual != input_reference:
            raise RuntimeError("Prepared luindex inputs do not match the established baseline")
        command = ["nsys", "profile", "--trace=cuda", "--sample=none", "--cpuctxsw=none",
                   f"--output={OUT / 'baseline'}", str(baseline_binary), "--graph", str(graph),
                   "--grammar", str(grammars[QUERY]), "--algo", "incremental"]
        (OUT / "manifest.json").write_text(json.dumps({
            "command": command, "inputs": actual, "baseline_build": baseline_hashes,
            "expected_build": baseline,
            "nsys": subprocess.check_output(["nsys", "--version"], text=True).strip(),
            "timeout_seconds": 900,
        }, indent=2) + "\n")
        with (OUT / "baseline.stdout").open("wb") as stdout, (OUT / "baseline.stderr").open("wb") as stderr:
            subprocess.run(command, env=env, stdout=stdout, stderr=stderr, timeout=900, check=True)
    output = (OUT / "baseline.stdout").read_text()
    if f"#SEdges: {EXPECTED}" not in output:
        raise RuntimeError("Profiled baseline returned an unexpected answer")
    with (OUT / "stats.csv").open("wb") as stdout, (OUT / "stats.stderr").open("wb") as stderr:
        subprocess.run(["nsys", "stats", "--report=cuda_api_sum,cuda_gpu_kern_sum,cuda_gpu_mem_time_sum",
                        "--format=csv", str(OUT / "baseline.nsys-rep")],
                       stdout=stdout, stderr=stderr, timeout=600, check=True)
    print("PASS profiled luindex baseline: 9677 pairs; stats exported")


if __name__ == "__main__":
    main()

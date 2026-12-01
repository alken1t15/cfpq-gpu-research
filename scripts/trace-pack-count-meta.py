"""Capture one CUDA trace to verify packed count_nz metadata transfers."""
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/flpq-all"
BUILD = ROOT / "build/gpu-pack-count-meta-isolated"
OUT = DATA / "gpu-pack-count-meta-baseline-source-profile-luindex"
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
    candidate_hashes = build_manifest["builds"]["trial"]
    for relative, expected in candidate_hashes.items():
        if sha256(ROOT / relative) != expected:
            raise RuntimeError(f"Candidate build hash changed: {relative}")
    baseline = json.loads((DATA / "gpu-fill-host-bins/manifest.json").read_text())["builds"]["trial"]
    for relative, expected in baseline.items():
        if sha256(ROOT / relative) != expected:
            raise RuntimeError(f"Baseline build hash changed: {relative}")
    candidate_lib = BUILD / "cuBool/cubool/libcubool.so"
    candidate_binary = BUILD / "cfra"
    env = dict(os.environ, LD_LIBRARY_PATH=str(candidate_lib.parent))
    env.pop("LD_PRELOAD", None)
    dependencies = subprocess.check_output(["ldd", str(candidate_binary)], env=env, text=True)
    if not any(line.split()[:3] == ["libcubool.so", "=>", str(candidate_lib)]
               for line in dependencies.splitlines()):
        raise RuntimeError(f"Unexpected candidate library: {dependencies}")
    input_reference = json.loads((DATA / "airflow-luindex-night/gpu-luindex/manifest.json").read_text())["inputs"]
    OUT.mkdir()
    with TemporaryDirectory() as scratch:
        graph, grammars = importer["prepare"](DATA / "6.0.0/graph/luindex.tar.gz", GRAPH,
                                               {QUERY}, Path(scratch))
        actual = {"graph.txt": sha256(graph), QUERY: sha256(grammars[QUERY])}
        if actual != input_reference:
            raise RuntimeError("Prepared luindex inputs do not match the established baseline")
        command = ["nsys", "profile", "--trace=cuda", "--sample=none", "--cpuctxsw=none",
                   f"--output={OUT / 'candidate'}", str(candidate_binary), "--graph", str(graph),
                   "--grammar", str(grammars[QUERY]), "--algo", "incremental"]
        (OUT / "manifest.json").write_text(json.dumps({
            "command": command, "inputs": actual, "candidate_build": candidate_hashes,
            "baseline_build": baseline,
            "baseline_trace": "java-profile-luindex-retry/luindex-nsys/pair-1-baseline.nsys-rep",
            "nsys": subprocess.check_output(["nsys", "--version"], text=True).strip(),
            "timeout_seconds": 900,
        }, indent=2) + "\n")
        with (OUT / "candidate.stdout").open("wb") as stdout, (OUT / "candidate.stderr").open("wb") as stderr:
            subprocess.run(command, env=env, stdout=stdout, stderr=stderr, timeout=900, check=True)
    output = (OUT / "candidate.stdout").read_text()
    if f"#SEdges: {EXPECTED}" not in output:
        raise RuntimeError("Profiled candidate returned an unexpected answer")
    with (OUT / "stats.csv").open("wb") as stdout, (OUT / "stats.stderr").open("wb") as stderr:
        subprocess.run(["nsys", "stats", "--report=cuda_api_sum,cuda_gpu_kern_sum,cuda_gpu_mem_time_sum",
                        "--format=csv", str(OUT / "candidate.nsys-rep")],
                       stdout=stdout, stderr=stderr, timeout=600, check=True)
    print("PASS profiled luindex candidate: 9677 pairs; stats exported")


if __name__ == "__main__":
    main()

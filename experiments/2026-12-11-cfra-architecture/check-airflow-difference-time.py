import json
import os
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory

run = runpy.run_path("experiments/2026-12-11-cfra-architecture/run-cfra.py")
out = Path("data/flpq-all/architecture-2026-12-11/cuda-difference-no-change").resolve()
build = Path("src/cfra/build-gpu-cuda124").resolve()
with TemporaryDirectory() as work, (out / "airflow-api.jsonl").open("x", buffering=1) as log:
    args, expected, _ = run["prepare"]("airflow", Path(work), "prov_derivation.cnf")
    for label in ("baseline", "candidate", "candidate", "baseline",
                  "candidate", "baseline", "baseline", "candidate"):
        lib = out / ("baseline/cuBool/cubool" if label == "baseline" else "candidate")
        env = dict(os.environ, LD_LIBRARY_PATH=str(lib), LD_PRELOAD=str(out / "profile/cubool-timer.so"))
        env.pop("CFRA_PAIRS", None)
        p = subprocess.run([str(build / "cfra"), *args, "--algo", "incremental"],
                           env=env, text=True, capture_output=True, check=True, timeout=60)
        if f"#SEdges: {expected}\n" not in p.stdout:
            raise ValueError("Incorrect result")
        total, = re.search(r"^AnalysisTime: ([\d.]+)$", p.stdout, re.MULTILINE).groups()
        details = {name: [int(calls), int(ns)] for name, calls, ns in
                   re.findall(r"^CUBOOL;([^;]+);(\d+);(\d+)$", p.stderr, re.MULTILINE)}
        row = dict(variant=label, analysis_seconds=float(total), operations=details)
        print(json.dumps(row), file=log)
        print(label, total, details["cuBool_Matrix_EWiseMulInverted"], flush=True)

import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
out = Path(sys.argv[1]).resolve()
build = root / "build/gpu-mxm-empty-size-read"
timer = data / "matrix-timing-night/cubool-timer.so"
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
hashes = json.loads((data / "mxm-empty-size-read-relations/manifest.json").read_text())["builds"]["trial"]
runner["verify_hashes"](hashes)
out.mkdir(parents=True)
grammar = "c_alias.cnf"
report = {"builds": hashes, "timer_sha256": hashlib.sha256(timer.read_bytes()).hexdigest(), "graphs": []}
for name, expected in (("arch", 5339563), ("apache", 92806768)):
    print("START", name, flush=True)
    with tempfile.TemporaryDirectory() as working:
        graph, grammars = runner["prepare"](data / f"6.0.0/graph/{name}.tar.gz", name, {grammar}, Path(working))
        stdout, stderr = out / f"{name}.stdout", out / f"{name}.stderr"
        result = runner["run_case"](
            [str(build / "cfra"), "--graph", str(graph), "--grammar", str(grammars[grammar]), "--algo", "incremental"],
            expected, 1200, stdout, stderr, build, timer)
        phases = {}
        for line in stderr.read_text(errors="replace").splitlines():
            if line.startswith("CUBOOL;"):
                _, api, calls, ns = line.split(";")
                phases[api] = {"calls": int(calls), "ns": int(ns)}
        status, reason, actual, seconds = result
        report["graphs"].append(dict(graph=name, grammar=grammar, status=status, reason=reason,
                                     expected=expected, actual=actual, seconds=seconds,
                                     inputs={path.name: runner["sha256"](path) for path in (graph, grammars[grammar])},
                                     matrix_timing=phases))
        (out / "timings.json").write_text(json.dumps(report, indent=2) + "\n")
        print(name, result, phases, flush=True)
if any(g["status"] != "pass" or not g["matrix_timing"] for g in report["graphs"]):
    raise SystemExit(1)

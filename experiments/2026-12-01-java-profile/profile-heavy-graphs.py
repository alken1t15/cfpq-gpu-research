"""Capture comparable CUDA timelines and cuBool API timings for selected catalog queries."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/flpq-all"
RUNNER = runpy.run_path(str(ROOT / "scripts/check-gpu-flpq-data.py"))
UNION_NS = runpy.run_path(str(ROOT / "scripts/summarize-cuda-trace.py"))["union_ns"]


def summarize(database):
    with sqlite3.connect(f"file:{database}?mode=ro", uri=True) as db:
        api = db.execute("""
            SELECT s.value, count(*), sum(r.end-r.start) FROM CUPTI_ACTIVITY_KIND_RUNTIME r
            JOIN StringIds s ON s.id=r.nameId GROUP BY s.value ORDER BY 3 DESC LIMIT 20
        """).fetchall()
        kernels = db.execute("""
            SELECT s.value, count(*), sum(k.end-k.start) FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN StringIds s ON s.id=k.demangledName GROUP BY k.demangledName ORDER BY 3 DESC LIMIT 25
        """).fetchall()
        copies = db.execute("""
            SELECT c.copyKind, e.label, c.bytes, count(*), sum(c.end-c.start)
            FROM CUPTI_ACTIVITY_KIND_MEMCPY c LEFT JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=c.copyKind
            GROUP BY c.copyKind,c.bytes ORDER BY 5 DESC LIMIT 20
        """).fetchall()
        copy_totals = db.execute("""
            SELECT e.label, count(*), sum(c.bytes), sum(c.end-c.start)
            FROM CUPTI_ACTIVITY_KIND_MEMCPY c LEFT JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=c.copyKind
            GROUP BY c.copyKind ORDER BY 4 DESC
        """).fetchall()
        activity = {}
        for kind in ("KERNEL", "MEMCPY", "MEMSET"):
            intervals = db.execute(f"SELECT start,end FROM CUPTI_ACTIVITY_KIND_{kind} ORDER BY start").fetchall()
            activity[kind.lower()] = dict(calls=len(intervals), sum_ns=sum(end - start for start, end in intervals),
                                          union_ns=UNION_NS(intervals))
    return dict(runtime_api=[dict(name=n, calls=c, ns=t) for n, c, t in api],
                kernels=[dict(name=n, calls=c, ns=t) for n, c, t in kernels], activity=activity,
                copies=[dict(kind=k, label=l, transfer_bytes=b, calls=c, ns=t) for k, l, b, c, t in copies],
                copy_totals=[dict(kind=k, calls=c, bytes=b, ns=t) for k, c, b, t in copy_totals])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--build", default="gpu-mxm-disjoint-union")
    parser.add_argument("--manifest", type=Path, default=DATA / "mxm-disjoint-union-relations/manifest.json")
    parser.add_argument("graphs", nargs="+")
    args = parser.parse_args()
    catalog = {row["graph"]: row for row in map(json.loads,
               (Path(__file__).with_name("disjoint-union-catalog.jsonl")).read_text().splitlines())}
    hashes = json.loads(args.manifest.read_text())["builds"]["trial"]
    build = ROOT / "build" / args.build
    required = {str(path.relative_to(ROOT)) for path in (build / "cfra", build / "cuBool/cubool/libcubool.so")}
    if set(hashes) != required:
        raise ValueError("Build and manifest do not match")
    RUNNER["verify_hashes"](hashes)
    args.out.mkdir()
    timer = args.out.resolve() / "cubool-timer.so"
    subprocess.run(["gcc-13", "-std=gnu11", "-O2", "-shared", "-fPIC", "-I",
                    str(ROOT / "src/cfra/cuBool/cubool/include"), str(Path(__file__).with_name("cubool-timer.c")),
                    "-ldl", "-o", str(timer)], check=True)
    env = dict(os.environ, LD_LIBRARY_PATH=str(build / "cuBool/cubool"))
    env.pop("LD_PRELOAD", None)
    profiler = subprocess.check_output(["nsys", "--version"], text=True).strip()
    for name in args.graphs:
        case = catalog[name]
        grammar, expected = case["grammar"], case["expected"]
        out = args.out.resolve() / name
        out.mkdir()
        with TemporaryDirectory() as work:
            graph, grammars = RUNNER["prepare"](DATA / f"6.0.0/graph/{name}.tar.gz", name, {grammar}, Path(work))
            inputs = {path.name: RUNNER["sha256"](path) for path in (graph, grammars[grammar])}
            baseline_inputs = json.loads((DATA / f"disjoint-union-catalog/inputs-{name}.json").read_text())
            if inputs != baseline_inputs:
                raise ValueError(f"Input hashes changed for {name}")
            command = ["nsys", "profile", "--trace=cuda", "--sample=none", "--cpuctxsw=none", "--export=sqlite",
                       f"--env-var=LD_PRELOAD={timer}", f"--output={out / 'cuda'}", str(build / "cfra"),
                       "--graph", str(graph), "--grammar", str(grammars[grammar]), "--algo", "incremental"]
            manifest = dict(graph=name, grammar=grammar, expected=expected, inputs=inputs, builds=hashes,
                            profiler=profiler, timer_sha256=RUNNER["sha256"](timer), command=command)
            (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
            print(f"START {name}", flush=True)
            with (out / "cuda.stdout").open("wb") as stdout, (out / "cuda.stderr").open("wb") as stderr:
                subprocess.run(command, env=env, stdout=stdout, stderr=stderr, timeout=1500, check=True)
        stdout = (out / "cuda.stdout").read_text()
        if not re.search(rf"^#SEdges: {expected}$", stdout, re.MULTILINE):
            raise RuntimeError(f"Unexpected answer on {name}")
        analysis = re.search(r"^AnalysisTime:\s*([0-9.]+)$", stdout, re.MULTILINE)
        matrix = {}
        for line in (out / "cuda.stderr").read_text(errors="replace").splitlines():
            if line.startswith("CUBOOL;"):
                _, api, calls, ns = line.split(";")
                matrix[api] = dict(calls=int(calls), ns=int(ns))
        if not matrix.get("cuBool_MxM", {}).get("calls"):
            raise RuntimeError(f"Missing cuBool API timings on {name}")
        report = dict(**manifest, actual=expected, traced_analysis_seconds=float(analysis[1]), matrix_api=matrix,
                      **summarize(out / "cuda.sqlite"))
        (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"PASS {name} {expected} pairs", flush=True)


if __name__ == "__main__":
    main()

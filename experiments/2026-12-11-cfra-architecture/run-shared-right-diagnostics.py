"""Verify exported pairs and profile independently of the uninstrumented catalog."""
import argparse
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
RUNNER = runpy.run_path(str(HERE / "run-cfra.py"))
ROOT = RUNNER["ROOT"]
sha256 = RUNNER["IMPORTER"]["sha256"]


def profile_summary(folder):
    result = RUNNER["trace_metrics"](folder)
    with sqlite3.connect((folder / "cuda.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        start, end = db.execute("""
            SELECT n.start, n.end FROM NVTX_EVENTS n LEFT JOIN StringIds s ON s.id=n.textId
            WHERE coalesce(n.text,s.value)='CFRA solve' AND n.end IS NOT NULL
        """).fetchone()
        result["d2h_by_size"] = [
            dict(bytes=size, calls=calls, ns=ns)
            for size, calls, ns in db.execute("""
                SELECT m.bytes, count(*), sum(m.end-m.start)
                FROM CUPTI_ACTIVITY_KIND_MEMCPY m JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=m.copyKind
                WHERE e.label='Device-to-Host' AND m.start>=? AND m.end<=?
                GROUP BY m.bytes ORDER BY m.bytes
            """, (start, end))
        ]
        result["classify_kernels"] = dict(zip(("launches", "blocks", "ns"), db.execute("""
            SELECT count(*), sum(k.gridX*k.gridY*k.gridZ), sum(k.end-k.start)
            FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
            WHERE (s.value LIKE '%count_nz_functor_t%operator()%' OR
                   s.value LIKE '%count_nz_functor_t%classify%')
              AND s.value LIKE '%kernel_call_impl%' AND k.start>=? AND k.end<=?
        """, (start, end)).fetchone()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("exact", "profile"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--graphs", nargs="+", required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)

    baseline = ROOT / "build/gpu-shared-right-baseline"
    candidate = ROOT / "build/gpu-shared-right-candidate"
    variants = {
        "baseline": (ROOT / "build/cfra-shared-right-base-src",
                     ROOT / "src/cfra/build-gpu-cuda124", baseline),
        "candidate": (ROOT, candidate, candidate),
    }
    known = {row["graph"]: row for row in map(json.loads, (
        HERE / "cuda-sparse-left-mxm-workspace-paired.jsonl").read_text().splitlines())}
    profile = args.mode == "profile"
    with TemporaryDirectory() as work, (out / "results.jsonl").open("w", buffering=1) as log:
        work = Path(work)
        builds = {}
        for name, (source, build, library_build) in variants.items():
            binary = RUNNER["relink"](source, work / name, diagnostic=True, profile=profile, build=build)
            lib = library_build / "cuBool/cubool/libcubool.so"
            builds[name] = dict(binary=str(binary), binary_sha256=sha256(binary),
                                library=str(lib), library_sha256=sha256(lib),
                                source=subprocess.check_output(
                                    ["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip())
        (out / "manifest.json").write_text(json.dumps(builds, indent=2) + "\n")
        for i, graph in enumerate(args.graphs):
            print(f"START {args.mode} {graph}", flush=True)
            graph_dir = work / graph
            graph_dir.mkdir()
            grammar = known[graph]["grammar"]
            command, expected, inputs = RUNNER["prepare"](graph, graph_dir, grammar)
            if inputs != known[graph]["inputs"]:
                raise ValueError(f"Input hashes changed for {graph}")
            row = dict(graph=graph, grammar=grammar, inputs=inputs, variants={})
            paths = []
            order = list(builds)
            if i % 2:
                order.reverse()
            for name in order:
                build = builds[name]
                folder = out / graph / name
                tracer = ("nsys", "profile", "--trace=cuda,nvtx", "--sample=none", "--cpuctxsw=none",
                          "--cuda-memory-usage=true", "--export=sqlite", f"--output={folder / 'cuda'}") if profile else ()
                metrics = RUNNER["run"](Path(build["binary"]), command, folder, expected, export=not profile,
                                        profiler=tracer, library_dir=Path(build["library"]).parent)
                if profile:
                    metrics.update(profile_summary(folder))
                else:
                    paths.append(folder / "pairs.bin")
                row["variants"][name] = metrics
            if not profile:
                archive = RUNNER["DATA"] / "graph" / f"{graph}.tar.gz"
                member = f"{graph}/queries/cfpq/{Path(grammar).stem}/results.mtx"
                row["reference"] = json.loads(subprocess.check_output(
                    ["python3", str(HERE / "verify-large-cfra-relation.py"), str(archive), member,
                     *map(str, paths)], text=True))
            print(json.dumps(row), file=log)
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()

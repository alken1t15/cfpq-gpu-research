"""Verify exported pairs and profile independently of the uninstrumented catalog."""
import argparse
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
import struct
import subprocess
import tarfile
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
RUNNER = runpy.run_path(str(HERE / "run-cfra.py"))
ROOT = RUNNER["ROOT"]
sha256 = RUNNER["IMPORTER"]["sha256"]


def verify_reference(graph, grammar, expected, paths, checker=None):
    archive = RUNNER["DATA"] / "graph" / f"{graph}.tar.gz"
    member = f"{graph}/queries/cfpq/{Path(grammar).stem}/results.mtx"
    with tarfile.open(archive, "r|gz") as source:
        for entry in source:
            if entry.name == member:
                if checker:
                    digest = hashlib.sha256()
                    with subprocess.Popen([checker, str(expected), *paths], stdin=subprocess.PIPE) as proc:
                        with source.extractfile(entry) as stream, proc.stdin as pipe:
                            for block in iter(lambda: stream.read(2**20), b""):
                                digest.update(block)
                                pipe.write(block)
                        if proc.wait() != 0:
                            raise ValueError(f"Reference check failed for {graph}: exit {proc.returncode}")
                    return dict(pairs=expected, answer_sha256=digest.hexdigest(),
                                exports=[dict(path=str(path), sha256=sha256(path)) for path in paths])
                matrix = source.extractfile(entry).read()
                break
        else:
            raise ValueError(f"Missing catalog relation for {graph}")
    header, *body = matrix.splitlines()
    if header.lower() != b"%%matrixmarket matrix coordinate pattern general":
        raise ValueError(f"Unexpected Matrix Market header for {graph}")
    dimensions, *coordinates = (line for line in body if line and not line.startswith(b"%"))
    rows, cols, size = map(int, dimensions.split())
    pairs = {tuple(map(int, line.split())) for line in coordinates}
    if len(coordinates) != size or len(pairs) != size or size != expected:
        raise ValueError(f"Unexpected coordinate count for {graph}")
    if any(not (0 <= i < rows and 0 <= j < cols) for i, j in pairs):
        raise ValueError(f"Coordinate out of range for {graph}")
    canonical = b"".join(struct.pack("<II", i, j) for i, j in sorted(pairs))
    for path in paths:
        if path.read_bytes() != canonical:
            raise ValueError(f"Different catalog relation in {path}")
    return dict(pairs=size, answer_sha256=hashlib.sha256(matrix).hexdigest(),
                exports=[dict(path=str(path), sha256=sha256(path)) for path in paths])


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
        kernels = db.execute("""
            SELECT k.end, k.end-k.start, k.gridX*k.gridY*k.gridZ,
                   s.value LIKE '%kernel_call_impl%' AND
                   (s.value LIKE '%count_nz_functor_t%operator ()%' OR
                    s.value LIKE '%count_nz_functor_t%classify%')
            FROM CUPTI_ACTIVITY_KIND_KERNEL k JOIN StringIds s ON s.id=k.demangledName
            WHERE k.start>=? AND k.end<=? ORDER BY k.end
        """, (start, end)).fetchall()
        classified = [(duration, blocks) for _, duration, blocks, matched in kernels if matched]
        result["classify_kernels"] = dict(launches=len(classified), blocks=sum(b for _, b in classified),
                                          ns=sum(t for t, _ in classified))
        ends = [finish for finish, _, _, _ in kernels]
        counters = Counter()
        copy_device_ns = 0
        runtime = {}
        for begin, duration, size, api, api_ns in db.execute("""
            SELECT m.start,m.end-m.start,m.bytes,s.value,r.end-r.start
            FROM CUPTI_ACTIVITY_KIND_MEMCPY m
            JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=m.copyKind
            LEFT JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId=m.correlationId
            LEFT JOIN StringIds s ON s.id=r.nameId
            WHERE e.label='Device-to-Host' AND m.start>=? AND m.end<=?
              AND m.bytes BETWEEN 36 AND 576 AND m.bytes%36=0
        """, (start, end)):
            previous = bisect_right(ends, begin) - 1
            if previous >= 0 and kernels[previous][3]:
                counters[size] += 1
                copy_device_ns += duration
                if api is not None:
                    metric = runtime.setdefault(api, dict(calls=0, ns=0))
                    metric["calls"] += 1
                    metric["ns"] += api_ns
        result["bin_counter_copies_by_size"] = dict(sorted(counters.items()))
        result["bin_counter_copy_device_ns"] = copy_device_ns
        result["bin_counter_copy_runtime"] = runtime
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("exact", "profile"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--graphs", nargs="+", required=True)
    parser.add_argument("--checkpoint", type=Path, help="Verified build with sources-*.tar.gz extracted to --base-tree")
    parser.add_argument("--base-tree", type=Path)
    parser.add_argument("--trial", type=Path)
    parser.add_argument("--witness-phases", action="store_true", help="Mark probe and delta phase submission ranges")
    parser.add_argument("--link-trial", action="store_true",
                        help="Use the trial CMake build when the candidate needs new cuBool symbols")
    parser.add_argument("--checker", type=Path, help="Compiled check-large-reference.cpp for large exports")
    args = parser.parse_args()
    if args.link_trial and not args.trial:
        parser.error("--link-trial requires --trial")
    out = args.out.resolve()
    out.mkdir(parents=True)

    baseline = ROOT / "build/gpu-shared-right-baseline"
    candidate = ROOT / "build/gpu-shared-right-candidate"
    variants = {
        "baseline": (ROOT / "build/cfra-shared-right-base-src",
                     ROOT / "src/cfra/build-gpu-cuda124", baseline),
        "candidate": (ROOT, candidate, candidate),
    }
    if any((args.checkpoint, args.base_tree, args.trial)):
        if not all((args.checkpoint, args.base_tree, args.trial)):
            parser.error("--checkpoint, --base-tree and --trial must be specified together")
        installed = ROOT / "src/cfra/build-gpu-cuda124"
        baseline = args.checkpoint.resolve()
        variants = {
            "baseline": (args.base_tree.resolve(), installed, baseline),
            "candidate": (ROOT, args.trial.resolve() if args.link_trial else installed, args.trial.resolve()),
        }
    known = {row["graph"]: row for row in map(json.loads, (
        HERE / "cuda-sparse-left-mxm-workspace-paired.jsonl").read_text().splitlines())}
    profile = args.mode == "profile"
    with TemporaryDirectory() as work, (out / "results.jsonl").open("w", buffering=1) as log:
        work = Path(work)
        builds = {}
        for name, (source, build, library_build) in variants.items():
            binary = RUNNER["relink"](source, work / name, diagnostic=True, profile=profile, build=build,
                                      witness_phases=args.witness_phases)
            lib = library_build / "cuBool/cubool/libcubool.so"
            git_args = ["git"]
            if name == "baseline" and not args.checkpoint:
                git_args += ["--git-dir", str(ROOT / ".git/worktrees" / source.name), "--work-tree", str(source)]
            revision = "HEAD"
            if name == "baseline" and args.checkpoint:
                revision = (out.parent / "base-source.txt").read_text().strip()
                for file in RUNNER["SOURCES"] + RUNNER["LAZY_SOURCES"]:
                    path = "src/cfra/src/" + file
                    saved = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)
                    if saved.replace(b"\r\n", b"\n") != (source / path).read_bytes().replace(b"\r\n", b"\n"):
                        raise ValueError(f"Different baseline source: {file}")
            builds[name] = dict(binary=str(binary), binary_sha256=sha256(binary),
                                library=str(lib), library_sha256=sha256(lib),
                                source=subprocess.check_output(
                                    [*git_args, "rev-parse", revision], cwd=ROOT, text=True).strip())
            if name == "baseline" and not args.checkpoint and builds[name]["source"] != (baseline / "source.txt").read_text().strip():
                raise ValueError("Baseline diagnostic source differs from the saved build")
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
                row["reference"] = verify_reference(graph, grammar, expected, paths, args.checker)
            print(json.dumps(row), file=log)
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()

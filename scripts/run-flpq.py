#!/usr/bin/env python3
"""Download verified FLPQ inputs, test CFRA and benchmark CFRA against FastMatrix."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import shlex
import shutil
import statistics
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/2026-12-11-cfra-architecture"
CACHE = ROOT / "data/flpq-all"
DATA = CACHE / "6.0.0"
CPU = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "cfpq-gpu-research/fastmatrix"
CPU_SOURCES = {
    "GraphBLAS": ("DrTimothyAldenDavis/GraphBLAS", "afbe9aaefe5df7632ca82b478d65d0f6c1e14db0"),
    "LAGraph": ("SparseLinearAlgebra/LAGraph", "0242764eb854986dc8ea0228020f0df62e498bd7"),
    "CFG_bench": ("homka122/CFG_bench", "ce2a4ca34fe3ed37ec0ba7037ebf251e5e84667a"),
}
BUILD = CACHE / "runtime/cfra-cuda124-f7b618ad"
CATALOG = "https://cfpq-data.storage.yandexcloud.net/6.0.0/"
RELEASE = "https://github.com/alken1t15/cfpq-gpu-research/releases/download/cfra-cuda124-f7b618ad/"
ARCHIVE = "cfra-cuda124-f7b618ad-linux-x86_64.tar.gz"
ARCHIVE_HASH = "df8ace0be75126a19d000d938d83efc8be04a3e8f5209a2430cbc1ee2eb51509"
METADATA = {
    "registry.json": "64dfc4552b0b92ad53e1d03f71c99774f0db34c4cafcc1f6126f807eead18e94",
    "reachable_pairs.csv": "831a8fd8d0532a82fb82cccc4efbc5d219a75343ed4b65d556ba1fba8f4a86db",
}
IMPORTER = runpy.run_path(str(ROOT / "scripts/check-gpu-flpq-data.py"))
sha = IMPORTER["sha256"]
LIBRARY = Path("cuBool/cubool/libcubool.so")
STOCK = json.loads((EXP / "compact-indexed-smallcpu-builds.json").read_text())
BINARIES = {
    Path("cfra"): STOCK["gpu"],
    LIBRARY: next(h for path, h in STOCK["libraries"].items() if path.endswith("/libcubool.so")),
}


def fetch(url, target, expected):
    if target.is_file() and sha(target) == expected:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        download = Path(tmp) / target.name
        subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--connect-timeout", "20",
                        "--max-time", "1800",
                        "--output", download, url], check=True)
        if sha(download) != expected:
            raise ValueError(f"SHA256 mismatch for {target.name}")
        download.replace(target)


def runtime():
    if all((BUILD / p).is_file() and sha(BUILD / p) == h for p, h in BINARIES.items()):
        return
    archive = BUILD.parent / ARCHIVE
    fetch(RELEASE + ARCHIVE, archive, ARCHIVE_HASH)
    with tarfile.open(archive, "r:gz") as source, TemporaryDirectory(dir=BUILD.parent) as tmp:
        stage = Path(tmp)
        for path, expected in BINARIES.items():
            member = source.getmember(f"{BUILD.name}/{path.name}")
            if not member.isfile():
                raise ValueError(f"Expected regular file in release: {member.name}")
            target = stage / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.extractfile(member) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if sha(target) != expected:
                raise ValueError(f"Runtime digest mismatch: {path}")
            target.chmod(0o755 if path.name == "cfra" else 0o644)
        for path in BINARIES:
            target = BUILD / path
            target.parent.mkdir(parents=True, exist_ok=True)
            (stage / path).replace(target)


def build_cpu(jobs, cmake):
    version = subprocess.check_output([cmake, "--version"], text=True).splitlines()[0].split()[-1]
    if tuple(map(int, version.split(".")[:2])) < (3, 23):
        raise ValueError("CPU build requires CMake 3.23 or newer. Use --cmake to select it.")
    CPU.mkdir(parents=True, exist_ok=True)
    for name, (repo, revision) in CPU_SOURCES.items():
        dest = CPU / name
        if not dest.exists():
            with TemporaryDirectory(dir=CPU) as temp:
                checkout = Path(temp) / name
                subprocess.run(["git", "init", "-q", checkout], check=True)
                subprocess.run(["git", "-C", checkout, "fetch", "--depth=1",
                                f"https://github.com/{repo}.git", revision], check=True)
                subprocess.run(["git", "-C", checkout, "checkout", "--detach", "FETCH_HEAD"], check=True)
                checkout.rename(dest)
        head = subprocess.check_output(["git", "-C", dest, "rev-parse", "HEAD"], text=True).strip()
        dirty = subprocess.check_output(["git", "-C", dest, "status", "--porcelain",
                                         "--untracked-files=no"], text=True)
        if head != revision or dirty:
            raise ValueError(f"{dest}: expected an unmodified checkout of {revision}")
    prefix = CPU / "local"
    lib = prefix / "lib"
    for name, flags in (
        ("GraphBLAS", ["-DGRAPHBLAS_COMPACT=ON", "-DGRAPHBLAS_USE_JIT=ON"]),
        ("LAGraph", [f"-DCMAKE_PREFIX_PATH={prefix}"]),
    ):
        build = CPU / (name.lower() + "-build")
        subprocess.run([cmake, "-S", CPU / name, "-B", build,
                        "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={prefix}",
                        "-DCMAKE_INSTALL_LIBDIR=lib", "-DSUITESPARSE_USE_CUDA=OFF",
                        "-DSUITESPARSE_DEMOS=OFF", *flags], check=True)
        subprocess.run([cmake, "--build", build, "--parallel", str(jobs)], check=True)
        subprocess.run([cmake, "--install", build], check=True)
    env = dict(os.environ, LIBRARY_PATH=str(lib), LD_LIBRARY_PATH=str(lib))
    subprocess.run(["make", "-j", str(jobs), "build/cfg_bench", "CC=gcc",
                    "CFLAGS=-O2 -Wall -Wextra -Wpedantic -Wno-sign-compare -D_GNU_SOURCE",
                    f"INCLUDES=-I{shlex.quote(str(prefix / 'include/suitesparse'))} -Isrc -Isrc/adapters"],
                   cwd=CPU / "CFG_bench", env=env, check=True)


def select(names):
    with (EXP / "five-runs-cases.csv").open(newline="") as src:
        cases = list(csv.DictReader(src))
    unknown = set(names) - {row["graph"] for row in cases}
    if unknown:
        raise ValueError(f"Unknown report graphs: {', '.join(sorted(unknown))}")
    return [row for row in cases if not names or row["graph"] in names]


def prepare(cases):
    for name, digest in METADATA.items():
        fetch(CATALOG + name, DATA / name, digest)
    registry = json.loads((DATA / "registry.json").read_text())["graphs"]
    for row in cases:
        name = row["graph"] + ".tar.gz"
        fetch(CATALOG + "graph/" + name, DATA / "graph" / name, registry[row["graph"]]["sha256"])


def test(out):
    subprocess.run([sys.executable, "-u", ROOT / "scripts/check-edge-cases.py",
                    "--gpu-build", BUILD, "--out", out], check=True)
    # Check an actual catalog graph as well as the small generated cases.
    row, = select(["atom"])
    prepare([row])
    with TemporaryDirectory(dir=CACHE) as tmp:
        graph, grammars = IMPORTER["prepare"](DATA / "graph/atom.tar.gz", "atom",
                                               {row["grammar"]}, Path(tmp))
        env = dict(os.environ, LD_LIBRARY_PATH=str(BUILD / LIBRARY.parent))
        env.pop("LD_PRELOAD", None)
        result = subprocess.run([BUILD / "cfra", "--algo", "incremental", "--graph", graph,
                                 "--grammar", grammars[row["grammar"]]], check=True, env=env,
                                capture_output=True, text=True, timeout=60)
    if f"#SEdges: {row['expected']}" not in result.stdout.splitlines():
        raise ValueError("Unexpected number of pairs on atom")
    (out / "atom.stdout").write_text(result.stdout)
    print(f"atom: {row['expected']} pairs", flush=True)


def summarize(out, cases):
    runs = [json.loads(line) for line in (out / "results.jsonl").read_text().splitlines()]
    columns = ["graph", "grammar", "expected", "cpu_seconds", "gpu_seconds", "cpu_ok", "gpu_ok"]
    with (out / "summary.csv").open("w", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=columns)
        writer.writeheader()
        for case in cases:
            graph = case["graph"]
            group = [r for r in runs if r["graph"] == graph]
            if [r["pair"] for r in group] != list(range(1, 6)):
                raise ValueError(f"Incomplete series: {graph}")
            row = dict(case)
            for side in ("cpu", "gpu"):
                times = [r["variants"][side]["wall_seconds"] for r in group
                         if r["variants"][side]["reference_match"]]
                row[f"{side}_ok"] = len(times)
                row[f"{side}_seconds"] = f"{statistics.median(times):.6f}" if len(times) == 5 else ""
            writer.writerow(row)
    print(out / "summary.csv")


def report(run_dir):
    if run_dir is None:
        subprocess.run([sys.executable, EXP / "make-five-runs-report.py"], check=True)
        return
    renderer = runpy.run_path(str(EXP / "make-five-runs-report.py"))["REPORT"]
    with (run_dir / "summary.csv").open(newline="") as src:
        summary = list(csv.DictReader(src))
    old_rows = renderer["table_rows"]()
    previous = runpy.run_path(str(EXP / "make-large-rdf-provenance-report.py"))
    old_rows.extend(previous["new_rows"]())
    categories = {r[1]: r[0] for r in old_rows}
    ordered = list(renderer["REPORT"]["CATEGORY"])
    rows = []
    for row in summary:
        graph = row["graph"]
        times = [renderer["fmt"](float(row[f"{side}_seconds"])) if row[f"{side}_seconds"] else "-"
                 for side in ("cpu", "gpu")]
        rows.append((categories[graph], graph, renderer["integer"](int(row["expected"])), *times))
    rows.sort(key=lambda row: ordered.index(row[0]))
    draw = renderer["draw"]
    out = run_dir / "comparison.pdf"
    draw.__globals__["OUT"] = out
    draw(rows, header_lines=[
        f"Графов в замере: {len(rows)}.",
        "FastMatrix (CFL_adv -t -efbl), CFRA (incremental, cuBool).",
        "Медианы пяти измерений полного времени запуска в секундах.",
        "Эталонные количества пар FLPQ_Data 6.0.0",
    ])
    print(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("list", "prepare", "benchmark", "all"):
        command = modes.add_parser(mode)
        command.add_argument("--graph", action="append", default=[], help="Select a report graph (repeatable)")
        if mode in ("benchmark", "all"):
            command.add_argument("--cfg", type=Path, default=CPU / "CFG_bench", help="Checkout containing build/cfg_bench")
            command.add_argument("--lib", type=Path, default=CPU / "local/lib", help="Directory with GraphBLAS and LAGraph")
            command.add_argument("--out", type=Path, required=True)
            command.add_argument("--resume", action="store_true")
            command.add_argument("--timeout", type=int, default=300)
            command.add_argument("--cpu-as-mib", type=int, default=6400)
            command.add_argument("--stock-cpu", action="store_true", help="Require original CPU binary and libraries")
    build = modes.add_parser("build-cpu")
    for command in (build, modes.choices["all"]):
        command.add_argument("--jobs", type=int, default=2)
        command.add_argument("--cmake", default="cmake", help="Path to CMake 3.23 or newer")
    modes.add_parser("test").add_argument("--out", type=Path, default=CACHE / "quickstart-tests")
    pdf = modes.add_parser("report", help="Generate the published PDF or a report for a new run")
    pdf.add_argument("--run-dir", type=Path, help="Directory containing summary.csv")
    args = parser.parse_args()
    cases = select(args.graph) if hasattr(args, "graph") else []
    if args.mode == "list":
        for row in cases:
            print(row["graph"], row["grammar"], row["expected"])
        return
    if args.mode == "report":
        report(args.run_dir)
        return
    if sys.platform != "linux":
        parser.error("This command requires Linux.")
    import fcntl

    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.mode == "build-cpu":
            if args.jobs < 1:
                parser.error("--jobs must be positive")
            build_cpu(args.jobs, args.cmake)
            return
        if args.mode in ("benchmark", "all"):
            if args.out.exists() != args.resume:
                parser.error("Use a new --out directory, or add --resume for an existing series")
            if not (args.cfg / "build/cfg_bench").is_file() or not args.lib.is_dir():
                if (args.mode == "all" and not args.resume and not args.stock_cpu
                        and args.cfg == CPU / "CFG_bench" and args.lib == CPU / "local/lib"):
                    if args.jobs < 1:
                        parser.error("--jobs must be positive")
                    build_cpu(args.jobs, args.cmake)
                else:
                    parser.error("Run build-cpu first or supply a built CFG_bench with --cfg and --lib")
        if args.mode in ("test", "all", "benchmark"):
            runtime()
        if args.mode == "test" or (args.mode == "all" and not args.resume):
            test(args.out if args.mode == "test" else args.out.with_name(args.out.name + "-tests"))
        if args.mode in ("prepare", "all", "benchmark"):
            prepare(cases)
        if args.mode in ("benchmark", "all"):
            command = [sys.executable, "-u", EXP / "run-five-runs.py", "--gpu-build", BUILD,
                       "--cfg", args.cfg, "--lib", args.lib, "--out", args.out,
                       "--timeout", str(args.timeout), "--cpu-as-mib", str(args.cpu_as_mib)]
            for name in args.graph:
                command.extend(("--graph", name))
            if args.resume:
                command.append("--resume")
            if not args.stock_cpu:
                command.append("--allow-other-cpu")
            subprocess.run(command, check=True)
            summarize(args.out, cases)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))

"""Pinned CFG_bench, FastMatrix dependencies, CUDA release and FLPQ downloads."""
import csv
import json
import os
from pathlib import Path
import runpy
import shlex
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/2026-12-11-cfra-architecture"
CACHE = ROOT / "data/flpq-all"
DATA = CACHE / "6.0.0"
CPU = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache").resolve() / "cfpq-gpu-research/fastmatrix"
CPU_SOURCES = {
    "GraphBLAS": ("DrTimothyAldenDavis/GraphBLAS", "afbe9aaefe5df7632ca82b478d65d0f6c1e14db0"),
    "LAGraph": ("SparseLinearAlgebra/LAGraph", "0242764eb854986dc8ea0228020f0df62e498bd7"),
    "CFG_bench": ("homka122/CFG_bench", "ce2a4ca34fe3ed37ec0ba7037ebf251e5e84667a"),
}
PATCH = ROOT / "scripts/cfg-bench-cfra-gpu.patch"
CATALOG = "https://cfpq-data.storage.yandexcloud.net/6.0.0/"
RELEASE = "https://github.com/alken1t15/cfpq-gpu-research/releases/download/"
IMPORTER = runpy.run_path(str(ROOT / "scripts/check-gpu-flpq-data.py"))
sha = IMPORTER["sha256"]
LIBRARY = Path("cuBool/cubool/libcubool.so")
CFG = CPU / ("CFG_bench-cfra-" + sha(PATCH)[:12])
LIB = CPU / "local/lib"
DEFAULT_GPU_OPTIONS = "all,middle"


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


def select_runtime(args):
    """Use the same plan for measured and released builds. Respect explicit paths."""
    if args.gpu_build is not None:
        return
    local = ROOT / "build/middle053"
    if local.is_dir():
        protocol = ROOT / "experiments/2026-12-26-shared-middle/java/manifest.json"
        pins = json.loads(protocol.read_text())
        hashes = pins["sha256"]
        # A release series must never be resumed with a different solver.
        use_local = True
        if args.resume:
            previous = json.loads((args.out / "manifest.json").read_text())
            use_local = previous["sha256"]["gpu"]["cfra"] == hashes["cfra"]
        if use_local:
            for name in (Path("cfra"), Path("cfra-pairs"), LIBRARY):
                if not (local / name).is_file() or sha(local / name) != hashes[name.name]:
                    raise ValueError(f"Local GPU build mismatch: {name}. Specify --gpu-build explicitly.")
            args.gpu_build = local
    if args.gpu_build is None:
        args.gpu_build = runtime()
    if args.gpu_options is None:
        args.gpu_options = DEFAULT_GPU_OPTIONS
    print(f"GPU: {args.gpu_build.name}, --gpu-options {args.gpu_options}", flush=True)


def runtime():
    release = json.loads((ROOT / "scripts/cuda-release.json").read_text())
    build = CACHE / "runtime" / release["tag"]
    files = release["sha256"]
    if not all((build / p).is_file() and sha(build / p) == h for p, h in files.items()):
        archive = build.parent / release["archive"]
        fetch(RELEASE + build.name + "/" + archive.name, archive, release["archive_sha256"])
        with tarfile.open(archive, "r:gz") as source, TemporaryDirectory(dir=build.parent) as tmp:
            for name, digest in files.items():
                member = source.getmember(f"{build.name}/{name}")
                if not member.isfile():
                    raise ValueError(f"Expected regular file in release: {member.name}")
                target = Path(tmp) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.extractfile(member) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                if sha(target) != digest:
                    raise ValueError(f"Runtime digest mismatch: {name}")
                target.chmod(0o755 if name.startswith("cfra") else 0o644)
            for name in files:
                target = build / name
                target.parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).replace(target)
    return build


def build_adapter(compiler_jobs):
    # Never patch a user's checkout or the cached upstream sources in place.
    if not CFG.exists():
        with TemporaryDirectory(dir=CPU) as temp:
            dest = Path(temp) / "CFG_bench"
            subprocess.run(["git", "clone", "-q", "--no-checkout", "--no-hardlinks",
                            CPU / "CFG_bench", dest], check=True)
            subprocess.run(["git", "-C", dest, "checkout", "--detach", CPU_SOURCES["CFG_bench"][1]], check=True)
            subprocess.run(["git", "-C", dest, "apply", "--index", PATCH], check=True)
            dest.rename(CFG)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=CFG, text=True).strip()
    delta = subprocess.check_output(["git", "-c", "diff.suppressBlankEmpty=true", "diff", "--no-color",
                                     "--no-ext-diff", "--abbrev=7", "--src-prefix=a/", "--dst-prefix=b/",
                                     "--unified=3", "HEAD"], cwd=CFG)
    extra = subprocess.check_output(["git", "ls-files", "--others", "src"], cwd=CFG)
    if revision != CPU_SOURCES["CFG_bench"][1] or delta != PATCH.read_bytes() or extra:
        raise ValueError(f"Unexpected CFG_bench changes in {CFG}")
    env = dict(os.environ, LIBRARY_PATH=str(LIB), LD_LIBRARY_PATH=str(LIB))
    include = shlex.quote(str(LIB.parent / "include/suitesparse"))
    subprocess.run(["make", "-B", "-j", str(compiler_jobs), "build/cfg_bench", "pairs-extractor",
                    "CC=gcc", "CFLAGS=-O2 -Wall -Wextra -Wpedantic -Wno-sign-compare -D_GNU_SOURCE",
                    f"INCLUDES=-I{include} -Isrc -Isrc/adapters"], cwd=CFG, env=env, check=True)
    print(f"CFG_bench with CFL_adv and CFRA_gpu: {CFG}\nLibraries: {LIB}", flush=True)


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
    build_adapter(compiler_jobs=jobs)


def select(names):
    with (EXP / "five-runs-cases.csv").open(newline="") as src:
        cases = list(csv.DictReader(src))
    controls = json.loads((ROOT / "scripts/flpq-controls.json").read_text())
    unknown = set(names) - {row["graph"] for row in cases + controls}
    if unknown:
        raise ValueError(f"Unknown report graphs: {', '.join(sorted(unknown))}")
    saved = {}
    keys = ("graph", "category", "grammar", "expected", "vertices", "archive_sha256", "cfg_bench_graph",
            "grammar_sha256", "cpu_grammar", "cpu_grammar_sha256")
    for line in (EXP / "cpu-solver-five.jsonl").read_text().splitlines():
        row = json.loads(line)
        entry = {k: row[k] for k in keys}
        if saved.setdefault(row["graph"], entry) != entry:
            raise ValueError(f"Inconsistent catalog: {row['graph']}")
    result = []
    for line in (EXP / "fill-rows-exact.jsonl").read_text().splitlines():
        row = json.loads(line)
        case = saved[row["graph"]]
        if (row["status"] != "exact" or row["reference_sha256"] != row["pairs_sha256"]
                or row["expected"] != case["expected"]):
            raise ValueError(f"Invalid coordinate reference for {row['graph']}")
        case["pairs_sha256"] = row["reference_sha256"]
    for row in cases:
        source = saved[row["graph"]]
        if ("pairs_sha256" not in source or source["grammar"] != row["grammar"]
                or source["expected"] != int(row["expected"])):
            raise ValueError(f"Unexpected catalog change for {row['graph']}")
        if not names or row["graph"] in names:
            result.append(source)
    result.extend(row for row in controls if row["graph"] in names)
    return result


def prepare(cases):
    # FLPQ updates the global registry even within one version. Pin each
    # input archive to the solver series instead of trusting a live index.
    for row in cases:
        name = row["graph"] + ".tar.gz"
        fetch(CATALOG + "graph/" + name, DATA / "graph" / name, row["archive_sha256"])

#!/usr/bin/env python3
"""Compare FastMatrix and CFRA via CFG_bench on FLPQ 6.0.0 (five independent solver timings)."""
import argparse
from pathlib import Path
import subprocess
import sys

import flpq_bench as bench
import flpq_runtime as rt


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return value


def path(text):
    return Path(text).expanduser().resolve()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode, help_text in (
        ("list", "Show selected tasks and effective grammars (offline)"),
        ("prepare", "Download and check selected FLPQ archives"),
        ("build-cpu", "Build CFG_bench with both adapters and FastMatrix dependencies"),
        ("test", "Run CFG_bench control configurations"),
        ("benchmark", "Run five measurements per task without preflight tests"),
        ("all", "Build as needed, test, then benchmark"),
        ("report", "Render comparison.pdf from an existing solver series"),
    ):
        cmd = modes.add_parser(mode, help=help_text)
        if mode in ("list", "prepare", "all", "benchmark"):
            cmd.add_argument("--graph", action="append", default=[], help="Select one graph (repeatable)")
        if mode in ("list", "test", "all", "benchmark"):
            cmd.add_argument("--backend", choices=("both", "cpu", "gpu"), default="both")
        if mode in ("list", "all", "benchmark"):
            cmd.add_argument("--grammar-source", choices=("flpq", "cfg"), default="flpq",
                             help="Source of the optimized CNF: FLPQ archive or historical CFG_bench")
            cmd.add_argument("--gpu-grammar", choices=("original", "rewritten", "both"), default="both",
                             help="Use original FLPQ, CFG_bench rewrites where available, or both (default)")
            cmd.add_argument("--cpu-grammar", choices=("match", "original", "rewritten", "both"),
                             help="Default: match GPU, or rewritten in CPU-only mode")
        if mode in ("all", "benchmark"):
            cmd.add_argument("--pdf", action="store_true", help="Prepare PDF dependencies and render comparison.pdf")
            cmd.add_argument("--resume", action="store_true", help="Continue the same series with identical arguments")
            cmd.add_argument("--verify-pairs", action="store_true", help="Also export coordinates outside timing")
            cmd.add_argument("--gpu-export", type=path, help="Diagnostic CFRA with CFRA_PAIRS support")
            cmd.add_argument("--cpu-export", type=path, help="Path to CFG_bench pairs_extractor")
        if mode in ("test", "all", "benchmark"):
            cmd.add_argument("--gpu-options", help=f"Default for automatic builds: {rt.DEFAULT_GPU_OPTIONS}. "
                             "Also accepts all (12 standard options), none, empty,format,lazy,block (-eflb), "
                             "all,format,lazy,block, all,borrow (immutable initial labels) "
                             "or all,middle (shared matrix products)")
            cmd.add_argument("--vram", action="store_true", help="Sample device memory every 5 ms")
            cmd.add_argument("--cfg", type=path, default=rt.CFG, help="CFG_bench checkout with build/cfg_bench")
            cmd.add_argument("--gpu-cfg", type=path, help="Separate patched checkout (defaults to --cfg)")
            cmd.add_argument("--lib", type=path, default=rt.LIB, help="GraphBLAS/LAGraph directory")
            cmd.add_argument("--gpu-build", type=path, help="Local CUDA build instead of the verified release")
            cmd.add_argument("--out", type=path, required=mode != "test", default=rt.CACHE / "quickstart-tests")
            cmd.add_argument("--timeout", type=positive, default=300, help="Seconds per process")
            cmd.add_argument("--cpu-as-mib", type=positive, default=6400, help="CPU address space limit, MiB")
            cmd.add_argument("--threads", type=positive, default=4, help="OMP_NUM_THREADS (default 4)")
            cmd.add_argument("--stock-cpu", action="store_true", help="Require original CPU-series binary hashes")
        if mode in ("build-cpu", "all", "test"):
            cmd.add_argument("--jobs", type=positive, default=2)
            cmd.add_argument("--cmake", default="cmake", help="CMake 3.23 or newer")
        if mode == "report":
            cmd.add_argument("--run-dir", type=path, required=True, help="Directory containing summary.csv")
    args = parser.parse_args()
    args.resume = getattr(args, "resume", False)
    args.verify_pairs = getattr(args, "verify_pairs", False)
    args.gpu_grammar = getattr(args, "gpu_grammar", "both")
    args.cpu_grammar = getattr(args, "cpu_grammar", None) or (
        "rewritten" if getattr(args, "backend", None) == "cpu" else "match")
    if getattr(args, "backend", None) == "cpu" and (getattr(args, "gpu_options", None) or getattr(args, "vram", False)):
        parser.error("GPU options require a GPU backend")
    if getattr(args, "gpu_options", None) == "sweep":
        parser.error("Use scripts/sweep-flpq.py for the in-process factorial experiment")
    return args


def configure(args, sides):
    args.gpu_cfg = args.gpu_cfg or args.cfg
    if not args.resume and args.mode in ("test", "all") and args.lib == rt.LIB and (
            ("cpu" in sides and args.cfg == rt.CFG) or ("gpu" in sides and args.gpu_cfg == rt.CFG)):
        if not (rt.CFG / "build/cfg_bench").is_file() or not rt.LIB.is_dir():
            rt.build_cpu(args.jobs, args.cmake)
    for side in sides:
        checkout = args.cfg if side == "cpu" else args.gpu_cfg
        bench.require((checkout / "build/cfg_bench").is_file() and args.lib.is_dir(),
                      f"Missing CFG_bench or libraries for {side}. Use build-cpu or all.")
    if "gpu" in sides:
        rt.select_runtime(args)
        args.gpu_export = getattr(args, "gpu_export", None) or args.gpu_build / "cfra-pairs"
    args.cpu_export = getattr(args, "cpu_export", None) or args.cfg / "build/pairs_extractor"


def main():
    args = parse_args()
    if args.mode == "report":
        from flpq_report import prepare_pdf, render
        prepare_pdf()
        render(args.run_dir)
        return
    cases = rt.select(args.graph) if hasattr(args, "graph") else []
    tasks = bench.plan(cases, args.backend, args.gpu_grammar, args.cpu_grammar, getattr(args, "grammar_source", "flpq")) if hasattr(args, "backend") else []
    if args.mode == "list":
        for task in tasks:
            print(task["graph"], task["mode"], task["grammar"], task["expected"], "+".join(task["backends"]))
        return
    if sys.platform != "linux":
        raise ValueError("This command requires Linux.")
    import fcntl

    rt.CACHE.mkdir(parents=True, exist_ok=True)
    with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.mode == "build-cpu":
            rt.build_cpu(args.jobs, args.cmake)
            return
        if args.mode == "prepare":
            rt.prepare(cases)
            return
        if args.mode != "test":
            bench.require(args.out.exists() == args.resume, "Use a new --out or --resume with an existing series")
        sides = list(bench.FLAGS) if args.backend == "both" else [args.backend]
        if getattr(args, "pdf", False):
            from flpq_report import prepare_pdf, render
            prepare_pdf()
        configure(args, sides)
        if args.mode == "test":
            bench.binaries(args, sides)
            bench.preflight(args, sides)
            return
        rt.prepare(cases)
        success = bench.run(args, cases, tasks, sides)
        if args.pdf:
            render(args.out)
        if not success:
            raise SystemExit("Some tasks failed. See statuses in summary.csv and individual logs.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))

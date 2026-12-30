#!/usr/bin/env python3
"""Compare FastMatrix and CFRA via CFG_bench on FLPQ 6.0.0 (five independent solver timings)."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import flpq_bench as bench
import flpq_runtime as rt


# Preserve CFG_bench's four letters. The other aliases belong to this launcher.
GPU_BASE = {
    "empty": bench.SHARED_FLAGS["empty"], "batch": "B", "prefix": "p", "share": "s",
    "factor": "F", "compact": "c", "delta": "d", "reuse": "r", "project": "P",
    "support": "S", "witness": "w", "disjoint": "D",
}
GPU_SHORT = {"all": "A", "none": "n", **GPU_BASE, **bench.SHARED_FLAGS,
             "middle": "m", "borrow": "R"}


def gpu_arguments(cmd):
    group = cmd.add_argument_group(
        "GPU optimizations",
        "Combine letters (-efbl or -Am) OR use --gpu-options. Either form replaces the GPU plan. "
        "CPU always uses -efbl. Automatic GPU builds default to -Am (all,middle).")
    group.add_argument("--gpu-options", metavar="LIST", help="Comma-separated names, e.g. all,middle,block")
    for name, letter in GPU_SHORT.items():
        group.add_argument("-" + letter, dest="gpu_short", action="append_const", const=name,
                           help={"all": "all (12 base options)", "none": "none (use alone)"}.get(name, name))


def gpu_selection(parser, args):
    if args.gpu_short and args.gpu_options is not None:
        parser.error("Choose either short GPU flags or --gpu-options, not both")
    if not args.gpu_short and args.gpu_options is None:
        return None
    names = args.gpu_short or args.gpu_options.split(",")
    if names == ["sweep"]:
        parser.error("Use scripts/sweep-flpq.py for the in-process factorial experiment")
    if "none" in names and len(names) != 1:
        parser.error("Use -n (none) alone")
    seen = set()
    for name in names:
        if name not in GPU_SHORT:
            parser.error(f"Unknown GPU option: {name!r}")
        if name in seen:
            parser.error(f"Duplicate GPU option: {name}")
        if "all" in names and name in GPU_BASE:
            parser.error(f"-A (all) already includes {name}")
        seen.add(name)
    return ",".join(names)


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return value


def path(text):
    return Path(text).expanduser().resolve()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode, help_text in (
        ("list", "Show selected tasks and effective grammars (offline)"),
        ("prepare", "Download and check selected FLPQ archives"),
        ("build-cpu", "Build CFG_bench with both adapters and FastMatrix dependencies"),
        ("test", "Run CFG_bench control configurations"),
        ("benchmark", "Run five measurements per task without preflight tests"),
        ("all", "Build as needed, test, then benchmark"),
        ("groups", "GPU: all 32 group combinations and -Am, five rounds and exact checks"),
        ("report", "Rebuild PDF and any per-graph group tables without new measurements"),
    ):
        cmd = modes.add_parser(mode, help=help_text)
        if mode in ("list", "prepare", "all", "benchmark", "groups"):
            cmd.add_argument("--graph", action="append", default=[], help="Select one graph (repeatable)")
        if mode in ("list", "test", "all", "benchmark"):
            cmd.add_argument("--backend", choices=("both", "cpu", "gpu"), default="both")
        if mode in ("list", "all", "benchmark", "groups"):
            cmd.add_argument("--grammar-source", choices=("flpq", "cfg"), default="flpq",
                             help="Source of the optimized CNF: FLPQ archive or historical CFG_bench")
            cmd.add_argument("--gpu-grammar", choices=("original", "rewritten", "both"), default="both",
                             help="Use original FLPQ, CFG_bench rewrites where available, or both (default)")
            if mode != "groups":
                cmd.add_argument("--cpu-grammar", choices=("match", "original", "rewritten", "both"),
                                 help="Default: match GPU, or rewritten in CPU-only mode")
        if mode == "groups":
            cmd.set_defaults(backend="gpu", verify_pairs=True, gpu_options=rt.DEFAULT_GPU_OPTIONS,
                             vram=False, cpu_as_mib=6400, stock_cpu=False)
            cmd.add_argument("--pdf", action=argparse.BooleanOptionalAction, default=True,
                             help="Write comparison.pdf in addition to the per-graph Markdown (default: on)")
            cmd.add_argument("--dry-run", action="store_true", help="List all configurations and counts offline")
            cmd.add_argument("--resume", action="store_true", help="Continue the same group experiment")
            cmd.add_argument("--gpu-export", type=path, help="Diagnostic CFRA with CFRA_PAIRS support")
        if mode in ("all", "benchmark"):
            cmd.add_argument("--pdf", action="store_true", help="Prepare PDF dependencies and render comparison.pdf")
            cmd.add_argument("--resume", action="store_true", help="Continue the same series with identical arguments")
            checks = cmd.add_mutually_exclusive_group()
            checks.add_argument("--verify-pairs", action="store_true", help="Also export coordinates outside timing")
            if mode == "all":
                checks.add_argument("--no-checks", action="store_true",
                                    help="Timing only: skip control tests, reference counts and coordinate exports")
                cmd.add_argument("--max-failures", type=int, choices=range(1, bench.REPEATS + 1), default=2,
                                 help="Stop repeats after N failures per graph, grammar and backend (default 2)")
            cmd.add_argument("--gpu-export", type=path, help="Diagnostic CFRA with CFRA_PAIRS support")
            cmd.add_argument("--cpu-export", type=path, help="Path to CFG_bench pairs_extractor")
        if mode in ("test", "all", "benchmark"):
            gpu_arguments(cmd)
            cmd.add_argument("--vram", action="store_true", help="Sample device memory every 5 ms")
            cmd.add_argument("--cpu-as-mib", type=positive, default=6400, help="CPU address space limit, MiB")
            cmd.add_argument("--stock-cpu", action="store_true", help="Require original CPU-series binary hashes")
        if mode in ("test", "all", "benchmark", "groups"):
            cmd.add_argument("--cfg", type=path, default=rt.CFG, help="CFG_bench checkout with build/cfg_bench")
            cmd.add_argument("--gpu-cfg", type=path, help="Separate patched checkout (defaults to --cfg)")
            cmd.add_argument("--lib", type=path, default=rt.LIB, help="GraphBLAS/LAGraph directory")
            cmd.add_argument("--gpu-build", type=path, help="Local CUDA build instead of the verified release")
            cmd.add_argument("--out", type=path, required=mode not in ("test", "groups"),
                             default=rt.CACHE / "quickstart-tests" if mode == "test" else None)
            cmd.add_argument("--timeout", type=positive, default=300, help="Seconds per process")
            cmd.add_argument("--threads", type=positive, default=4, help="OMP_NUM_THREADS (default 4)")
        if mode in ("build-cpu", "all", "test", "groups"):
            cmd.add_argument("--jobs", type=positive, default=2)
            cmd.add_argument("--cmake", default="cmake", help="CMake 3.23 or newer")
        if mode == "report":
            cmd.add_argument("--run-dir", type=path, required=True, help="Directory containing summary.csv")
    args = parser.parse_args(argv)
    if args.mode == "groups" and not args.dry_run and args.out is None:
        parser.error("groups requires --out DIR or --dry-run")
    if hasattr(args, "gpu_short"):
        args.gpu_options = gpu_selection(parser, args)
    args.resume = getattr(args, "resume", False)
    args.verify_pairs = getattr(args, "verify_pairs", False)
    args.no_checks = getattr(args, "no_checks", False)
    args.max_failures = getattr(args, "max_failures", bench.REPEATS)
    args.gpu_grammar = getattr(args, "gpu_grammar", "both")
    args.cpu_grammar = getattr(args, "cpu_grammar", None) or (
        "rewritten" if getattr(args, "backend", None) == "cpu" else "match")
    if getattr(args, "backend", None) == "cpu" and (getattr(args, "gpu_options", None) or getattr(args, "vram", False)):
        parser.error("GPU options require a GPU backend")
    return args


def configure(args, sides):
    args.gpu_cfg = args.gpu_cfg or args.cfg
    if not args.resume and args.mode in ("test", "all", "groups") and args.lib == rt.LIB and (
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
        if json.loads((args.run_dir / "manifest.json").read_text())["schema"] == "cfg-bench-groups-v1":
            from flpq_group_report import render as group_report
            group_report(args.run_dir, GPU_SHORT, GPU_BASE)
        else:
            render(args.run_dir)
        return
    cases = rt.select(args.graph) if hasattr(args, "graph") else []
    tasks = bench.plan(cases, args.backend, args.gpu_grammar, args.cpu_grammar, getattr(args, "grammar_source", "flpq")) if hasattr(args, "backend") else []
    if args.mode == "groups":
        import flpq_groups
        flpq_groups.describe(tasks, verbose=args.dry_run)
        if args.dry_run:
            return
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
        if args.mode == "groups":
            from flpq_group_report import render as group_report
            success = flpq_groups.run(args, cases, tasks)
            group_report(args.out, GPU_SHORT, GPU_BASE, pdf=args.pdf)
            if not success:
                raise SystemExit("Some GPU configurations failed. See summary.csv and individual logs.")
            return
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

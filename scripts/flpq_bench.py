"""Run one CFG_bench adapter per process. Times always come from the adapter."""
import csv
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from uuid import uuid4

from flpq_runtime import EXP, LIBRARY, PATCH, ROOT, sha

REPEATS = 5
SHARED_FLAGS = {"empty": "e", "format": "f", "lazy": "l", "block": "b"}
FLAGS = {"cpu": ["-t", "-a", "CFL_adv", "-efbl"], "gpu": ["-t", "-a", "CFRA_gpu"]}
REWRITES = {"java_points_to.cnf": "java_points_to_rewritten.cnf",
            "c_alias.cnf": "c_alias_rewritten.cnf"}
MURAVEV = {
    "java_points_to.cnf": "c62916deaa6d956637e4d89be7a28596d031de833b9741ebbbc8c9bdd0817f6a",
    "c_alias.cnf": "cdd206f8bb1890693a897543e335720758f23f5b27f257bf5a8f5f131907c342",
}
ANSI = re.compile(r"\x1b\[[0-9;]*m")
RESULT = re.compile(r"Result:\s*(\d+) \(Return code: 0\) \[OK\] \((\d+(?:\.\d+)?) sec\)")
UNCHECKED_RESULT = re.compile(r"Result:\s*(\d+) \(Return code: 0\) \[Unknown\] \((\d+(?:\.\d+)?) sec\)")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def plan(cases, backend, gpu_grammar, cpu_grammar, source="flpq"):
    """Deduplicate unchanged grammars. A row is always a single graph and CNF."""
    requests = {"cpu": gpu_grammar if cpu_grammar == "match" else cpu_grammar, "gpu": gpu_grammar}
    tasks = []
    for case in cases:
        original = case["grammar"]
        rewritten = REWRITES.get(original)
        require((rewritten or original) == case["cpu_grammar"], f"Unexpected grammar for {case['graph']}")
        if rewritten and source == "flpq":
            rewritten = original.replace(".cnf", "_muravev2024.cnf")
        for mode, grammar in (("original", original), ("rewritten", rewritten)):
            if not grammar:
                continue
            sides = [side for side, request in requests.items()
                     if backend in ("both", side) and (not rewritten or request in ("both", mode))]
            if sides:
                digest = case["grammar_sha256"] if mode == "original" else case["cpu_grammar_sha256"]
                if grammar.endswith("_muravev2024.cnf"):
                    digest = MURAVEV[original]
                tasks.append(dict(graph=case["graph"], category=case["category"], mode=mode,
                                  grammar=grammar, grammar_sha256=digest, graph_sha256=case["cfg_bench_graph"],
                                  expected=case["expected"], vertices=case["vertices"], backends=sides,
                                  pairs_sha256=case["pairs_sha256"], archive_sha256=case["archive_sha256"]))
    return tasks


def schedule(tasks, graph_index):
    """Reverse both the grammar order and CPU/GPU order on successive rounds."""
    for repeat in range(1, REPEATS + 1):
        reverse = (repeat - 1 + graph_index) % 2
        for task in reversed(tasks) if reverse else tasks:
            sides = task["backends"]
            for position, side in enumerate(reversed(sides) if reverse else sides, start=1):
                yield task, repeat, position, side


def inputs(case, tasks, cfg, work, *, no_checks=False):
    selection = work / "one.csv"
    name = case["graph"]
    selection.write_text(f"graph,grammar,expected\n{name},{case['grammar']},{case['expected']}\n")
    prepared = work / "cfg"
    extra = ["--include-muravev"] if any(t["grammar"].endswith("_muravev2024.cnf") for t in tasks) else []
    subprocess.run([sys.executable, ROOT / "scripts/prepare-cfg-bench.py", "--out", prepared,
                    "--case-list", selection, "--pinned", *extra], env=dict(os.environ, TMPDIR=str(work)), check=True)
    with (prepared / name / "case.csv").open(newline="") as src:
        (graph, original, count), = csv.reader(src)
    require(int(count) == case["expected"] and sha(Path(graph)) == case["cfg_bench_graph"]
            and sha(Path(original)) == case["grammar_sha256"], f"FLPQ input mismatch: {name}")
    configs = {}
    for task in tasks:
        mode = task["mode"]
        rules = Path(original)
        if extra and mode == "rewritten":
            rules = prepared / name / task["grammar"]
        elif mode == "rewritten":
            rules = work / task["grammar"]
            rules.write_bytes((cfg / "data/grammars" / rules.name).read_bytes())
        require(sha(rules) == task["grammar_sha256"], f"CNF mismatch: {rules.name}")
        require(not any(c in str(rules) + graph for c in ",\r\n"), "Invalid CFG_bench CSV path")
        config = work / (mode + ".csv")
        # CFG_bench maps -1 to CONFIG_RESULT_UNKNOWN for both adapters.
        config.write_text(f"{graph},{rules},{-1 if no_checks else count}\n")
        configs[mode] = config
    return configs


def environment(args, side):
    env = dict(os.environ, OMP_NUM_THREADS=str(args.threads), OMP_DYNAMIC="FALSE", LC_ALL="C")
    for key in ("LD_PRELOAD", "CFRA_PAIRS", "CFRA_BIN", "CFRA_CUBOOL_ERROR_LOG"):
        env.pop(key, None)
    paths = [str(args.lib)]
    if side == "gpu":
        env["CFRA_BIN"] = str(args.gpu_build / "cfra")
        paths.insert(0, str(args.gpu_build / LIBRARY.parent))
    env["LD_LIBRARY_PATH"] = os.pathsep.join(paths)
    return env


def linked(binary, env, directory, names):
    text = subprocess.check_output(["ldd", binary], text=True, env=env)
    require("not found" not in text, text)
    libs = {}
    for name in names:
        match = re.search(r"^\s*" + re.escape(name) + r" => (.+?)\s+\(0x[0-9a-f]+\)", text, re.M)
        require(match and Path(match[1]).samefile(directory / name), f"{binary}: unexpected {name} in ldd")
        libs[name] = sha(directory / name)
    return libs


def binaries(args, sides):
    result = {}
    for side in sides:
        cfg = args.cfg if side == "cpu" else args.gpu_cfg
        exe = cfg / "build/cfg_bench"
        env = environment(args, side)
        libs = linked(exe, env, args.lib, ["libgraphblas.so.10", "liblagraph.so.1", "liblagraphx.so.1"])
        help_text = subprocess.check_output([exe, "-h"], env=env, stderr=subprocess.STDOUT, text=True)
        require(FLAGS[side][2] in help_text, f"{exe} lacks {FLAGS[side][2]}. Run build-cpu with the supplied patch.")
        hashes = {"cfg_bench": sha(exe), **libs}
        if side == "gpu":
            cfra = args.gpu_build / "cfra"
            hashes.update(linked(cfra, env, args.gpu_build / LIBRARY.parent, ["libcubool.so"]))
            usage = subprocess.check_output([cfra, "--help"], env=env, text=True, stderr=subprocess.STDOUT)
            require("--solver-time" in usage and "--cfg-bench-input" in usage,
                    f"{cfra} lacks the GPU solver timer or CFG_bench input support")
            if args.vram or args.gpu_options is not None:
                require("--gpu-options" in usage and "--gpu-options" in help_text,
                        "Build CFRA and CFG_bench from source for GPU options or VRAM sampling")
            if set((args.gpu_options or "").split(",")) & {"format", "lazy", "block"}:
                require("format,lazy,block" in usage and "format,lazy,block" in help_text,
                        "Rebuild CFRA and CFG_bench from this branch for -f, -l and -b")
            if "borrow" in (args.gpu_options or "").split(","):
                require(",borrow" in usage, "Rebuild CFRA with support for immutable initial labels")
            if "middle" in (args.gpu_options or "").split(","):
                require(",middle" in usage, "Rebuild CFRA with support for shared middle products")
            hashes["cfra"] = sha(cfra)
            if args.verify_pairs:
                linked(args.gpu_export, env, args.gpu_build / LIBRARY.parent, ["libcubool.so"])
                hashes["cfra-pairs"] = sha(args.gpu_export)
        else:
            if args.stock_cpu:
                stock = json.loads((EXP / "cpu-solver-five-builds.json").read_text())
                original = {Path(p).name: h for p, h in stock["libraries"].items()}
                require(hashes == {"cfg_bench": stock["cpu"], **original},
                        "The CPU binary or libraries differ from the original CPU series")
            if args.verify_pairs:
                linked(args.cpu_export, env, args.lib, libs)
                hashes["pairs_extractor"] = sha(args.cpu_export)
        result[side] = hashes
    return result


def hardware(sides):
    info = {"cpu": next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                         if line.startswith("model name")), "unknown")}
    if "gpu" in sides:
        info["cuda_visible_devices"] = os.environ.get("CUDA_VISIBLE_DEVICES")
        try:
            info["gpu"] = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                text=True, timeout=15, stderr=subprocess.STDOUT).splitlines()
        except (OSError, subprocess.SubprocessError):
            info["gpu"] = []
    return info


def adapter_flags(args, side):
    flags = FLAGS[side].copy()
    if side == "gpu":
        selected = (args.gpu_options or "").split(",")
        if all(name in SHARED_FLAGS for name in selected):
            require(len(set(selected)) == len(selected), "Duplicate shared GPU flag")
            flags.append("-" + "".join(SHARED_FLAGS[name] for name in selected))
        elif args.gpu_options is not None:
            flags.extend(["--gpu-options", args.gpu_options])
        if args.vram:
            flags.append("--vram")
    return flags


def manifest(args, tasks, sides):
    sources = [Path(__file__), ROOT / "scripts/run-flpq.py", PATCH, ROOT / "scripts/prepare-cfg-bench.py",
               ROOT / "scripts/check-gpu-flpq-data.py", ROOT / "scripts/flpq_runtime.py"]
    if args.verify_pairs and "cpu" in sides:
        sources.append(ROOT / "scripts/canonical-entries.cpp")
    return dict(schema="cfg-bench-solver-v1", tasks=tasks, timers={"cpu": "adapter.run", "gpu": "SolverTime"},
                commands={s: adapter_flags(args, s) for s in sides}, threads=args.threads, timeout=args.timeout,
                cpu_as_mib=args.cpu_as_mib, repeats=REPEATS, warmup=0, verify_pairs=args.verify_pairs,
                preflight=args.mode == "all" and not args.no_checks,
                gpu_grammar=args.gpu_grammar, cpu_grammar=args.cpu_grammar,
                **(dict(no_checks=args.no_checks, max_failures=args.max_failures) if args.mode == "all" else {}),
                hardware=hardware(sides), sha256=binaries(args, sides),
                sources={p.name: sha(p) for p in sources})


def launch(command, cwd, env, folder, timeout, cpu_as_mib=None):
    """On timeout or Ctrl+C also stop the CFRA child created by the adapter."""
    import resource

    def limits():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if cpu_as_mib:
            size = cpu_as_mib * 1024**2
            resource.setrlimit(resource.RLIMIT_AS, (size, size))

    folder.mkdir(parents=True)
    start = time.monotonic()
    timed_out = False
    with (folder / "stdout").open("xb") as stdout, (folder / "stderr").open("xb") as stderr:
        with subprocess.Popen(command, cwd=cwd, env=env, stdout=stdout, stderr=stderr,
                              preexec_fn=limits, start_new_session=True) as process:
            try:
                process.wait(timeout=timeout)
            except BaseException as exc:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                if not isinstance(exc, subprocess.TimeoutExpired):
                    raise
                timed_out = True
    return dict(wall_seconds=time.monotonic() - start, exit_code=process.returncode, timeout=timed_out,
                stdout_sha256=sha(folder / "stdout"), stderr_sha256=sha(folder / "stderr"))


def result(record, folder, expected):
    clean = ANSI.sub("", (folder / "stdout").read_text(errors="replace"))
    lines = [line.strip() for line in clean.splitlines() if line.strip().startswith("Result:")]
    pattern = UNCHECKED_RESULT if expected is None else RESULT
    match = pattern.fullmatch(lines[0]) if len(lines) == 1 else None
    count = re.match(r"Result:\s*(\d+)", lines[0]) if len(lines) == 1 else None
    pairs = int(count[1]) if count else None
    seconds = float(match[2]) if match else None
    if record["timeout"]:
        status = "timeout"
    elif "[Wrong]" in clean or (match and expected is not None and pairs != expected):
        status = "wrong_count"
    elif record["exit_code"] or "[Failed]" in clean:
        error = (folder / "stderr").read_text(errors="replace")
        status = "oom" if re.search(r"\bout of memory\b|cudaErrorMemoryAllocation", error, re.I) else "error"
        if status == "error" and ("CUBOOL_STATUS_MEM_OP_FAILED" in error or "cuBool error 4 at " in error):
            status = "memory_error"
    elif not match or not math.isfinite(seconds):
        status = "invalid_output"
    else:
        status = "ok"
    rss = re.search(r"^PeakRSSKiB: (\d+)$", clean, re.M)
    vram = re.search(r"^DevicePeakBytes: (\d+) Samples: (\d+)$", clean, re.M)
    return dict(status=status, pairs=pairs, reference_match=None if expected is None else status == "ok",
                rss_kib=int(rss[1]) if rss else None, device_peak_bytes=int(vram[1]) if vram else None,
                device_samples=int(vram[2]) if vram else None,
                solver_seconds=seconds if status == "ok" else None)


def run_adapter(args, side, config, folder, env=None):
    cfg = args.cfg if side == "cpu" else args.gpu_cfg
    return launch([cfg / "build/cfg_bench", *adapter_flags(args, side), "-c", config], cfg,
                  env or environment(args, side), folder, args.timeout, args.cpu_as_mib if side == "cpu" else None)


def recover(folder, out):
    if folder.exists():
        target = out / "interrupted" / uuid4().hex / folder.relative_to(out)
        target.parent.mkdir(parents=True)
        folder.rename(target)


def measure(args, task, side, repeat, position, config):
    folder = args.out / task["graph"] / task["mode"] / f"{repeat}-{side}"
    path = folder / "record.json"
    identity = dict(graph=task["graph"], grammar=task["grammar"], mode=task["mode"], backend=side,
                    repeat=repeat, position=position,
                    expected=None if getattr(args, "no_checks", False) else task["expected"],
                    graph_sha256=task["graph_sha256"], grammar_sha256=task["grammar_sha256"])
    if path.exists():
        record = json.loads(path.read_text())
        validate(record, folder, identity)
        return record
    recover(folder, args.out)
    record = run_adapter(args, side, config, folder)
    record.update(identity, **result(record, folder, identity["expected"]))
    write_json(path, record)
    print(task["graph"], task["mode"], repeat, side, record["status"], record["solver_seconds"], flush=True)
    return record


def validate(record, folder, identity):
    for key, value in identity.items():
        require(record[key] == value, f"{folder}: changed {key}")
    for stream in ("stdout", "stderr"):
        require(sha(folder / stream) == record[stream + "_sha256"], f"{folder}: changed {stream}")
    parsed = result(record, folder, identity["expected"])
    require(all(record[k] == v for k, v in parsed.items()), f"{folder}: inconsistent result")


def verify(args, task, side, config, tool):
    """Compare canonical coordinates in a separate, untimed process."""
    folder = args.out / task["graph"] / task["mode"] / ("pairs-" + side)
    saved = folder / "verification.json"
    if saved.exists():
        record = json.loads(saved.read_text())
        for stream in ("stdout", "stderr"):
            require(sha(folder / stream) == record[stream + "_sha256"], f"Changed verification log: {folder}")
        require(record["status"] != "exact" or record["pairs_sha256"] == task["pairs_sha256"],
                f"Changed verification record: {folder}")
        return record["status"]
    recover(folder, args.out)
    env = environment(args, side)
    with TemporaryDirectory(dir=args.out) as temp:
        binary = Path(temp) / "pairs.bin"
        if side == "gpu":
            env.update(CFRA_BIN=str(args.gpu_export), CFRA_PAIRS=str(binary))
            record = run_adapter(args, side, config, folder, env)
            status = result(record, folder, task["expected"])["status"]
        else:
            record = launch([args.cpu_export, "-c", config, "-o", temp], args.cfg, env, folder,
                            args.timeout, args.cpu_as_mib)
            files = list(Path(temp).glob("*.result"))
            status = "timeout" if record["timeout"] else "export_error"
            if record["exit_code"] == 0 and len(files) == 1:
                with files[0].open("rb") as src, binary.open("wb") as dst:
                    try:
                        subprocess.run([tool, str(task["vertices"]), str(task["expected"])],
                                       stdin=src, stdout=dst, timeout=args.timeout, check=True)
                        status = "ok"
                    except subprocess.TimeoutExpired:
                        status = "timeout"
                    except subprocess.CalledProcessError:
                        status = "invalid_coordinates"
        digest = sha(binary) if binary.is_file() else None
        if status == "ok":
            status = "exact" if digest == task["pairs_sha256"] else "coordinate_mismatch"
        record.update(pairs_sha256=digest, status=status)
        write_json(saved, record)
        print(task["graph"], task["mode"], side, status, flush=True)
        return status


def preflight(args, sides):
    for dataset in ("configs/for_test.csv", "tests/data/configs/all.csv"):
        for side in sides:
            cfg = args.cfg if side == "cpu" else args.gpu_cfg
            folder = args.out / "tests" / side / Path(dataset).stem
            recover(folder, args.out)
            record = run_adapter(args, side, dataset, folder)
            clean = ANSI.sub("", (folder / "stdout").read_text(errors="replace"))
            lines = [line.strip() for line in clean.splitlines() if line.strip().startswith("Result:")]
            with (cfg / dataset).open(newline="") as src:
                counts = [int(row[2]) for row in csv.reader(src) if row]
            matches = [RESULT.fullmatch(line) for line in lines]
            require(record["exit_code"] == 0 and not record["timeout"] and counts and all(matches)
                    and [int(m[1]) for m in matches] == counts, f"CFG_bench tests failed: {folder}")
            print(f"{side}: {dataset} OK ({len(counts)})", flush=True)


def summarize(task, runs, checks, *, max_failures=REPEATS, no_checks=False):
    import statistics
    row = {key: task[key] for key in ("category", "graph", "mode", "grammar", "expected")}
    for side in FLAGS:
        subset = [r for r in runs if r["backend"] == side and r["mode"] == task["mode"]]
        expected = list(range(1, REPEATS + 1)) if side in task["backends"] else []
        attempts = len(subset)
        stopped = (0 < attempts < len(expected) and subset[-1]["status"] != "ok"
                   and sum(r["status"] != "ok" for r in subset) == max_failures)
        require([r["repeat"] for r in subset] == (expected[:attempts] if stopped else expected),
                f"Incomplete series: {row} {side}")
        times = [r["solver_seconds"] for r in subset if r["status"] == "ok"]
        errors = sorted({r["status"] for r in subset if r["status"] != "ok"})
        status = ",".join(errors) or ("ok" if subset else "not_requested")
        check = checks.get(side, ("unchecked" if no_checks else "counts_only") if subset else "")
        if check not in ("exact", "counts_only", "unchecked", "skipped", ""):
            status = check
        for metric in ("rss_kib", "device_peak_bytes"):
            row[side + "_" + metric] = max((r[metric] for r in subset if r.get(metric) is not None), default="")
        row[side + "_status"] = status
        if max_failures < REPEATS:
            row[side + "_omitted"] = len(expected) - attempts
        row[side + "_ok"] = len(times)
        row[side + "_pairs"] = check
        row[side + "_mean_s"] = f"{statistics.mean(times):.9f}" if status == "ok" else ""
        row[side + "_stdev_s"] = f"{statistics.stdev(times):.9f}" if status == "ok" else ""
    return row


def run(args, cases, tasks, sides):
    meta = manifest(args, tasks, sides)
    if args.no_checks:
        print("Timing only: no control tests, reference counts or coordinate comparisons.", flush=True)
    path = args.out / "manifest.json"
    if args.resume:
        require(json.loads(path.read_text()) == meta, "Build, inputs, runner or parameters changed. Use a new --out.")
    else:
        args.out.mkdir(parents=True)
        write_json(path, meta)
    passed = args.out / "tests/passed.json"
    if meta["preflight"] and not passed.exists():
        preflight(args, sides)
        write_json(passed, meta["sha256"])

    rows, records = [], []
    with TemporaryDirectory(dir=args.out) as temp:
        tool = Path(temp) / "canonical-entries"
        for index, case in enumerate(cases):
            group = [t for t in tasks if t["graph"] == case["graph"]]
            block = []
            with TemporaryDirectory(dir=temp) as work:
                # On resume rebuild the failure counters from validated records before
                # unpacking a potentially large archive for any remaining work.
                configs = None

                def config_for(mode, log):
                    nonlocal configs
                    if log.exists():
                        return None
                    if configs is None:
                        rules_dir = args.cfg if "cpu" in sides else args.gpu_cfg
                        configs = inputs(case, group, rules_dir, Path(work), no_checks=args.no_checks)
                    return configs[mode]

                failures = {}
                for task, repeat, position, side in schedule(group, index):
                    mode = task["mode"]
                    key = (mode, side)
                    log = args.out / case["graph"] / mode / f"{repeat}-{side}/record.json"
                    if failures.get(key, 0) >= args.max_failures:
                        require(not log.exists(), f"Unexpected record after failure limit: {log}")
                        continue
                    record = measure(args, task, side, repeat, position, config_for(mode, log))
                    block.append(record)
                    if record["status"] != "ok":
                        failures[key] = failures.get(key, 0) + 1
                        if failures[key] == args.max_failures and repeat < REPEATS:
                            print(case["graph"], mode, side, f"omitting {REPEATS - repeat} repeats "
                                  f"after {args.max_failures} failures", flush=True)
                records.extend(block)
                for task in group:
                    checks = {}
                    if args.verify_pairs:
                        for side in task["backends"]:
                            mode = task["mode"]
                            log = args.out / case["graph"] / mode / f"pairs-{side}/verification.json"
                            if failures.get((mode, side)):
                                checks[side] = "skipped"
                                continue
                            if side == "cpu" and not log.exists() and not tool.exists():
                                subprocess.run(["g++", "-std=c++20", "-O2", ROOT / "scripts/canonical-entries.cpp",
                                                "-o", tool], check=True)
                            checks[side] = verify(args, task, side, config_for(mode, log), tool)
                    rows.append(summarize(task, block, checks, max_failures=args.max_failures,
                                          no_checks=args.no_checks))

    require(manifest(args, tasks, sides) == meta, "Build or environment changed during the series")
    raw = args.out / "results.jsonl"
    raw.with_suffix(".tmp").write_text("".join(json.dumps(r) + "\n" for r in records))
    raw.with_suffix(".tmp").replace(raw)
    summary = args.out / "summary.csv"
    with summary.with_suffix(".tmp").open("w", newline="", encoding="utf-8") as dest:
        writer = csv.DictWriter(dest, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary.with_suffix(".tmp").replace(summary)
    write_json(args.out / "completed.json", {p.name: sha(p) for p in (path, raw, summary)})
    print(f"{len(rows)} tasks, {len(records)} runs. {summary}", flush=True)
    return all(r[s + "_status"] in ("ok", "not_requested") for r in rows for s in FLAGS)

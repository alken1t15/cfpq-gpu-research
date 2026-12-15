"""Alternate CFRA and CFL_adv in fresh processes on the same FLPQ tasks in Linux."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import resource
import runpy
import subprocess
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
RUN = runpy.run_path(str(HERE / "run-cfra.py"))
ROOT = RUN["ROOT"]
sha = RUN["IMPORTER"]["sha256"]


def run(cmd, env, cwd, folder, expected, cpu, timeout, cpu_as_mib):
    folder.mkdir()

    def limit_memory():
        if cpu and cpu_as_mib:
            limit = cpu_as_mib * 2**20
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=timeout,
                              preexec_fn=limit_memory if cpu_as_mib else None)
        seconds = time.perf_counter() - t0
        stdout, stderr, status = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as e:
        seconds = time.perf_counter() - t0
        stdout, stderr, status = e.stdout or b"", e.stderr or b"", None
    (folder / "stdout").write_bytes(stdout)
    (folder / "stderr").write_bytes(stderr)
    output = re.sub(r"\x1b\[[0-9;]*m", "", stdout.decode(errors="replace"))
    pattern = r"Result:\s*(\d+) \(Return code: 0\) \[OK\]" if cpu else r"#SEdges:\s*(\d+)"
    counts = re.findall(pattern, output)
    ok = status == 0 and counts == [str(expected)]
    return dict(ok=ok, wall_seconds=seconds, exit_code=status,
                counts=counts, timed_out=status is None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfg", type=Path, required=True)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--gpu", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graphs", nargs="+")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--cpu-as-mib", type=int, default=0,
                        help="Virtual address space bound per FastMatrix process in MiB (0 = inherited)")
    args = parser.parse_args()
    if args.repeats < 1 or args.timeout < 1 or args.cpu_as_mib < 0:
        parser.error("Expected positive --repeats and --timeout and nonnegative --cpu-as-mib")
    repo, gpu, out = args.cfg.resolve(), args.gpu.resolve(), args.out.resolve()
    out.mkdir(parents=True)
    baseline = {r["graph"]: r for r in map(json.loads, (HERE / "cuda-shared-right-batch-paired.jsonl").read_text().splitlines())}
    graphs = args.graphs or list(baseline)
    env = os.environ.copy()
    env.pop("LD_PRELOAD", None)
    env.pop("CFRA_PAIRS", None)
    cpu_env = dict(env, LD_LIBRARY_PATH=str(args.lib.resolve()))
    gpu_env = dict(env, LD_LIBRARY_PATH=str(gpu / "cuBool/cubool"))
    cpu_bin, gpu_bin = repo / "build/cfg_bench", gpu / "cfra"
    libs = {}
    for binary, local in [(cpu_bin, cpu_env), (gpu_bin, gpu_env)]:
        linked = subprocess.check_output(["ldd", binary], text=True, env=local)
        if "not found" in linked or (binary == gpu_bin and
                f"libcubool.so => {gpu / 'cuBool/cubool/libcubool.so'} " not in linked):
            raise RuntimeError(linked)
        for lib in re.findall(r"=> (/\S+) ", linked):
            if lib.startswith(local["LD_LIBRARY_PATH"] + "/"):
                libs[lib] = sha(Path(lib))
    manifest = dict(cpu=sha(cpu_bin), gpu=sha(gpu_bin), libraries=libs,
                    cpu_source=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip(),
                    gpu_source=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    modes=["CFL_adv -t -efbl", "incremental"], repeats=args.repeats, timeout=args.timeout,
                    cpu_as_mib=args.cpu_as_mib, threads=env.get("OMP_NUM_THREADS"), graphs=graphs)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    with (out / "results.jsonl").open("x", buffering=1) as log:
        for index, graph in enumerate(graphs):
            row = baseline[graph]
            grammar = row["grammar"]
            folder = out / graph
            folder.mkdir()
            with TemporaryDirectory() as work:
                work = Path(work)
                selected = work / "one.csv"
                selected.write_text(f"graph,grammar\n{graph},{grammar}\n")
                # Both graph representations reside on the same filesystem.
                cfg = work / "cfg"
                subprocess.run(["python3", ROOT / "scripts/prepare-cfg-bench.py",
                                "--out", cfg, "--case-list", selected], check=True)
                gpu_args, expected, hashes = RUN["prepare"](graph, work, grammar)
                cfg_hashes = json.loads((cfg / "inputs.json").read_text())[graph]
                case = cfg / graph / "case.csv"
                with case.open() as f:
                    c_graph, c_grammar, count = next(csv.reader(f))
                if (int(count) != expected or hashes != row["inputs"] or
                        hashes["graph.txt"] != cfg_hashes["cfra_graph"] or
                        sha(Path(c_grammar)) != hashes[grammar] or sha(Path(c_graph)) != cfg_hashes["cfg_bench_graph"]):
                    raise ValueError(f"Different inputs for {graph}")
                commands = {
                    "cpu": ([cpu_bin, "-t", "-a", "CFL_adv", "-efbl", "-c", case], cpu_env, repo),
                    "gpu": ([gpu_bin, *gpu_args, "--algo", "incremental"], gpu_env, ROOT),
                }
                for n in range(args.repeats + 1):
                    order = list(commands)
                    if (index + n) % 2:
                        order.reverse()
                    results = {}
                    for key in order:
                        print("START", graph, n, key, flush=True)
                        results[key] = run(*commands[key], folder / f"{n}-{key}", expected,
                                           key == "cpu", args.timeout, args.cpu_as_mib)
                    entry = dict(graph=graph, grammar=grammar, hashes=cfg_hashes, expected=expected,
                                 phase="warmup" if n == 0 else "measure", pair=n, order=order, variants=results)
                    print(json.dumps(entry), file=log)
                    if not all(v["ok"] for v in results.values()):
                        print("FAIL", graph, results, flush=True)
                        break


if __name__ == "__main__":
    main()

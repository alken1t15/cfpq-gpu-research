"""Pair the two stock binaries on FLPQ cases outside the small comparison set."""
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
ROOT, DATA, IMP = (RUN[k] for k in ("ROOT", "DATA", "IMPORTER"))
sha = IMP["sha256"]
GPU = ROOT / "src/cfra/build-gpu-cuda124"
STOCK = json.loads((HERE / "fastmatrix-product-rows-builds.json").read_text())


def prepare(name, work):
    info = json.loads((DATA / "registry.json").read_text())["graphs"][name]
    with (DATA / "reachable_pairs.csv").open(encoding="utf-8-sig") as src:
        row, = [r for r in csv.DictReader(src) if r["graph"] == name and r["query_class"] == "cfpq"]
    grammar = row["grammar"]
    expected = int(row["num_reachable_pairs"]) if row["num_reachable_pairs"] else None
    archive = DATA / "graph" / (name + ".tar.gz")
    if sha(archive) != info["sha256"] or grammar != info["category"] + ".cnf":
        raise ValueError(f"{name}: archive or grammar mismatch")
    graph, paths = IMP["prepare"](archive, name, {grammar}, work)
    rules = paths[grammar]
    # Same indexed labels as prepare-cfg-bench.py. Keep a single source graph
    # and grammar, including the dimension marker for trailing isolated nodes.
    templates = set(rules.read_text().split())
    indexed = re.compile(r"(.+_i)_(0|[1-9][0-9]*)")
    cpu_graph = work / (name + ".g")
    highest, edges, markers = -1, 0, 0
    with graph.open() as src, cpu_graph.open("w") as dst:
        for line in src:
            i, j, label = line.split()
            highest = max(highest, int(i), int(j))
            edges += 1
            markers += label.startswith("__cfra_dimension")
            m = indexed.fullmatch(label)
            if m and m[1] in templates:
                label = f"{m[1]}\t{m[2]}"
            dst.write(f"{i}\t{j}\t{label}\n")
    if highest + 1 != info["num_nodes"] or edges != 2 * info["num_edges"] + markers or markers > 1:
        raise ValueError((name, highest + 1, edges, markers, info))
    case = work / "case.csv"
    case.write_text(f"{cpu_graph},{rules},{expected if expected is not None else -1}\n")
    inputs = dict(graph=name, grammar=grammar, expected=expected, vertices=highest + 1,
                  original_edges=info["num_edges"], input_edges=edges, markers=markers,
                  archive_sha256=info["sha256"], cfra_graph=sha(graph),
                  cfg_bench_graph=sha(cpu_graph), grammar_sha256=sha(rules))
    return inputs, case, ["--graph", str(graph), "--grammar", str(rules), "--algo", "incremental"]


def launch(cmd, cwd, env, folder, args, cpu):
    folder.mkdir()

    def limits():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if cpu:
            cap = args.cpu_as_mib * 2**20
            resource.setrlimit(resource.RLIMIT_AS, (cap, cap))

    t = time.perf_counter()
    try:
        p = subprocess.run(cmd, env=env, cwd=cwd, timeout=args.timeout, capture_output=True, preexec_fn=limits)
        seconds = time.perf_counter() - t
        out, err, code = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired as ex:
        seconds = time.perf_counter() - t
        out, err, code = ex.output or b"", ex.stderr or b"", None
    (folder / "stdout").write_bytes(out)
    (folder / "stderr").write_bytes(err)
    return dict(wall_seconds=seconds, exit_code=code, timeout=code is None, stdout_sha256=sha(folder / "stdout"),
                stderr_sha256=sha(folder / "stderr")), re.sub(r"\x1b\[[0-9;]*m", "", out.decode(errors="replace"))


def binaries(args):
    env = os.environ.copy()
    for k in ("LD_PRELOAD", "CFRA_PAIRS"):
        env.pop(k, None)
    gpu_dir = getattr(args, "gpu_build", None) or GPU
    cpu, gpu = args.cfg / "build/cfg_bench", gpu_dir / "cfra"
    envs = dict(cpu=dict(env, LD_LIBRARY_PATH=str(args.lib)), gpu=dict(env, LD_LIBRARY_PATH=str(gpu_dir / "cuBool/cubool")))
    cpu_source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=args.cfg, text=True).strip()
    manifest = dict(cpu_source=cpu_source, cpu=sha(cpu), gpu=sha(gpu), libraries={})
    for key, path in (("cpu", cpu), ("gpu", gpu)):
        linked = subprocess.check_output(["ldd", path], env=envs[key], text=True)
        if "not found" in linked:
            raise RuntimeError(linked)
        for dep in re.findall(r"=> (/.+?) +\(0x[0-9a-f]+\)", linked):
            if dep.startswith(envs[key]["LD_LIBRARY_PATH"] + "/"):
                manifest["libraries"][dep] = sha(Path(dep))
    for side in ("cpu", "gpu"):
        dependency_root = envs[side]["LD_LIBRARY_PATH"] + "/"
        actual = {Path(p).name: v for p, v in manifest["libraries"].items() if p.startswith(dependency_root)}
        expected = {Path(p).name: v for p, v in STOCK["libraries"].items()
                    if (Path(p).name == "libcubool.so") == (side == "gpu")}
        if not actual or (side == "gpu" and actual != expected):
            raise ValueError(f"{side}: linked library missing or differs from stock comparison")
        if side == "cpu" and getattr(args, "allow_other_cpu", False):
            for name in ("libgraphblas.", "liblagraph.", "liblagraphx."):
                if not any(path.startswith(name) for path in actual):
                    raise ValueError(f"{name} must be loaded from --lib")
            continue
        if actual != expected or manifest[side] != STOCK[side]:
            raise ValueError(f"{side}: binary or libraries differ from stock comparison")
        if side == "cpu" and cpu_source != STOCK["cpu_source"]:
            raise ValueError("FastMatrix revision differs from stock comparison")
    manifest.update(graphs=args.graphs, timeout=args.timeout, cpu_as_mib=args.cpu_as_mib,
                    threads=env.get("OMP_NUM_THREADS"), modes=STOCK["modes"],
                    source=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    script_sha256=sha(Path(__file__)))
    return manifest, envs, cpu, gpu


def measure(key, command, folder, args, inputs):
    rec, text = launch(*command, folder, args, key == "cpu")
    expected = inputs["expected"]
    if key == "cpu":
        status = "Unknown" if expected is None else "OK"
        counts = re.findall(r"Result:\s*(\d+) \(Return code: 0\) \[" + status + r"\]", text)
    else:
        counts = re.findall(r"#SEdges:\s*(\d+)", text)
        dims = re.findall(r"Graph: (\d+) vertices, (\d+) labels, (\d+) edges", text)
        if rec["exit_code"] == 0:
            (n, labels, m), = dims
            if (int(n), int(m)) != (inputs["vertices"], inputs["input_edges"]):
                raise ValueError(dims)
            rec["labels"] = int(labels)
            rec["analysis_seconds"] = float(re.search(r"AnalysisTime:\s*(\S+)", text)[1])
    rec["pairs"] = int(counts[0]) if len(counts) == 1 else None
    rec["completed"] = rec["exit_code"] == 0 and rec["pairs"] is not None
    rec["reference_match"] = None if expected is None else rec["completed"] and rec["pairs"] == expected
    if not rec["completed"]:
        rec["error"] = (folder / "stderr").read_text(errors="replace")[-500:] or text[-250:]
    return rec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfg", type=Path, required=True)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--graphs", nargs="+", required=True)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--cpu-as-mib", type=int, default=6400)
    args = parser.parse_args()
    manifest, envs, cpu, gpu = binaries(args)
    args.out.mkdir(parents=True)
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    with (args.out / "results.jsonl").open("x", buffering=1) as log:
        for i, g in enumerate(args.graphs):
            print("prepare", g, flush=True)
            folder = args.out / g
            folder.mkdir()
            with TemporaryDirectory() as tmp:
                inputs, case, options = prepare(g, Path(tmp))
                commands = dict(cpu=([cpu, "-t", "-a", "CFL_adv", "-efbl", "-c", case], args.cfg, envs["cpu"]),
                                gpu=([gpu, *options], ROOT, envs["gpu"]))
                for n in range(3):
                    order = ["gpu", "cpu"] if (i + n) % 2 else ["cpu", "gpu"]
                    pair = {}
                    for key in order:
                        print("start", g, n, key, flush=True)
                        pair[key] = measure(key, commands[key], folder / f"{n}-{key}", args, inputs)
                        print(key, pair[key]["exit_code"], pair[key]["pairs"], round(pair[key]["wall_seconds"], 3), flush=True)
                    same = all(r["completed"] and r["reference_match"] is not False for r in pair.values())
                    same = same and pair["cpu"]["pairs"] == pair["gpu"]["pairs"]
                    print(json.dumps(dict(**inputs, phase="measure" if n else "warmup", pair=n, order=order,
                                          comparable=same, variants=pair)), file=log)
                    if not same:
                        break
    if binaries(args)[0] != manifest:
        raise RuntimeError("Run configuration changed")


if __name__ == "__main__":
    main()

"""Compare CFG_bench's separate CFL_adv pair exports to verified CFRA exports."""
import argparse
import csv
import json
import os
from pathlib import Path
import resource
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUN = runpy.run_path(str(HERE / "run-cfra.py"))
ROOT = RUN["ROOT"]
sha = RUN["IMPORTER"]["sha256"]


def check(checker, count, text, binaries):
    # The text export has zero-based (row, column) pairs and no header.
    # Bounds are already checked against the real dimensions for both binaries.
    with subprocess.Popen([checker, str(count), *binaries], stdin=subprocess.PIPE) as proc:
        with text.open("rb") as src, proc.stdin as pipe:
            pipe.write(b"%%MatrixMarket matrix coordinate pattern general\n")
            pipe.write(f"4294967295 4294967295 {count}\n".encode())
            shutil.copyfileobj(src, pipe, 2**20)
        if proc.wait():
            raise ValueError(f"{text}: coordinate comparison failed ({proc.returncode})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timings", type=Path, required=True)
    parser.add_argument("--extractor", type=Path, required=True)
    parser.add_argument("--checker", type=Path, required=True)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--candidate-tag", default="recursive-factor",
                        help="Prefix of the single exact or split exact-pairs and exact-rest GPU journals")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    timing = json.loads((args.timings / "manifest.json").read_text())
    rows = list(map(json.loads, (args.timings / "results.jsonl").read_text().splitlines()))
    env = dict(os.environ, LD_LIBRARY_PATH=str(args.lib.resolve()))
    env.pop("LD_PRELOAD", None)
    linked = subprocess.check_output(["ldd", args.extractor], env=env, text=True)
    libs = {p: d for p, d in timing["libraries"].items() if p.startswith(env["LD_LIBRARY_PATH"] + "/")}
    if not libs or any(p not in linked or sha(Path(p)) != d for p, d in libs.items()):
        raise RuntimeError(f"Different CPU libraries: {linked}")
    (args.out / "manifest.json").write_text(json.dumps(dict(
        extractor=sha(args.extractor), checker=sha(args.checker), libraries=libs,
        timings_sha256=sha(args.timings / "results.jsonl"), cpu_as_mib=timing["cpu_as_mib"],
        candidate_tag=args.candidate_tag,
        timeout=timing["timeout"]), indent=2) + "\n")

    def limit_memory():
        if timing["cpu_as_mib"]:
            limit = timing["cpu_as_mib"] * 2**20
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    split = ("exact-pairs", "exact-rest")
    journals = ("exact",) if (HERE / f"{args.candidate_tag}-exact.jsonl").is_file() else split
    datasets = []
    for tag, parts in (("functional-delta", split), (args.candidate_tag, journals)):
        datasets.append({r["graph"]: r for group in parts
                         for r in map(json.loads, (HERE / f"{tag}-{group}.jsonl").read_text().splitlines())})
    for group in journals:
        manifest = json.loads((HERE / f"{args.candidate_tag}-{group}-builds.json").read_text())
        lib = manifest["candidate"]["library_sha256"]
        if [v for k, v in timing["libraries"].items() if k.endswith("/libcubool.so")] != [lib]:
            raise ValueError(f"{group}: candidate library differs from the timed build")
    with (args.out / "results.jsonl").open("x", buffering=1) as log:
        for graph in timing["graphs"]:
            pair = next(r for r in rows if r["graph"] == graph and r["phase"] == "warmup")
            grammar, count = pair["grammar"], pair["expected"]
            record = dict(graph=graph, grammar=grammar, pairs=count)
            paths = []
            for group, variant in zip(datasets, ("baseline", "candidate")):
                ref = group[graph]
                if (ref["inputs"] != {"graph.txt": pair["hashes"]["cfra_graph"], grammar: pair["hashes"]["grammar"]}
                        or ref["reference"]["pairs"] != count):
                    raise ValueError(f"{graph}: incompatible GPU inputs or count")
                export = next(x for x in ref["reference"]["exports"] if Path(x["path"]).parent.name == variant)
                path = Path(export["path"])
                if sha(path) != export["sha256"]:
                    raise ValueError(f"{graph}: GPU export changed")
                paths.append(path)
            a, b = [group[graph]["reference"] for group in datasets]
            if (a["answer_sha256"] != b["answer_sha256"]
                    or len({p["sha256"] for r in (a, b) for p in r["exports"]}) != 1):
                raise ValueError(f"{graph}: incompatible GPU outputs")
            record["gpu_pairs_sha256"] = a["exports"][0]["sha256"]
            record["reference_sha256"] = a["answer_sha256"]
            if not pair["variants"]["cpu"]["ok"]:
                print(json.dumps(dict(record, status="cpu_warmup_failed")), file=log)
                continue
            folder = args.out / graph
            folder.mkdir()
            with TemporaryDirectory() as work:
                work = Path(work)
                selected = work / "one.csv"
                selected.write_text(f"graph,grammar\n{graph},{grammar}\n")
                cfg, output = work / "cfg", work / "pairs"
                output.mkdir()
                subprocess.run(["python3", ROOT / "scripts/prepare-cfg-bench.py",
                                "--out", cfg, "--case-list", selected], check=True)
                if json.loads((cfg / "inputs.json").read_text())[graph] != pair["hashes"]:
                    raise ValueError(f"{graph}: different CPU inputs")
                case = cfg / graph / "case.csv"
                with case.open() as f:
                    c_graph, c_grammar, expected = next(csv.reader(f))
                if (sha(Path(c_graph)) != pair["hashes"]["cfg_bench_graph"]
                        or sha(Path(c_grammar)) != pair["hashes"]["grammar"] or int(expected) != count):
                    raise ValueError(f"{graph}: different CPU files")
                with (folder / "stdout").open("wb") as out, (folder / "stderr").open("wb") as err:
                    try:
                        proc = subprocess.run([args.extractor, "-c", case, "-o", output],
                                              env=env, stdout=out, stderr=err, timeout=timing["timeout"],
                                              preexec_fn=limit_memory)
                        code = proc.returncode
                    except subprocess.TimeoutExpired:
                        code = None
                if code != 0:
                    print(json.dumps(dict(record, status="export_failed", code=code)), file=log)
                    continue
                text, = output.iterdir()
                check(args.checker, count, text, paths)
                print(json.dumps(dict(record, status="exact", cpu_text_sha256=sha(text))), file=log)
                print("EXACT", graph, count, flush=True)


if __name__ == "__main__":
    main()

"""Replay stock inputs for coordinate checks, CPU retries and a CSR allocation census."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PAIR = runpy.run_path(str(HERE / "large-java-name.py"))
RUN, ROOT, GPU, sha = (PAIR[k] for k in ("RUN", "ROOT", "GPU", "sha"))
verify = runpy.run_path(str(HERE / "run-shared-right-diagnostics.py"))["verify_reference"]
TOOLS = ROOT / "build/fastmatrix-diagnostics"


def diagnostic(tmp):
    # Compile a temporary copy. Count exactly the labels passing the existing
    # test at the start of the input loop, without building any of the matrices.
    instrument = RUN["instrument"]

    def add_probe(name, code, profile):
        code = instrument(name, code, profile)
        if name != "incremental_algo/incremental_algo.cpp":
            return code
        hook = "    for (auto& [label, edges] : graph.edges_by_label()) {"
        begin = code.index(hook)
        end = code.index("        std::vector<cuBool_Index> rows(edges.size())", begin)
        loop = code[begin:end]
        probe = r'''
    if (std::getenv("CFRA_INPUT_CENSUS")) {
        size_t labels = 0, entries = 0;
''' + loop + r'''
            ++labels;
            entries += edges.size();
        }
        std::printf("Census %zu %zu %zu\n", labels, entries, sizeof(cuBool_Index));
        return {};
    }
'''
        return "#include <cstdio>\n" + RUN["insert_once"](code, hook, probe + hook)

    relink = RUN["relink"]
    relink.__globals__["instrument"] = add_probe
    try:
        return relink(ROOT, tmp / "probe", build=GPU, diagnostic=True)
    finally:
        relink.__globals__["instrument"] = instrument


def canonical(text, output, n, count):
    last = (-1, -1)
    with subprocess.Popen(["sort", "-S", "96M", "-k1,1n", "-k2,2n", text],
                          env=dict(os.environ, LC_ALL="C"), stdout=subprocess.PIPE) as sort:
        with output.open("xb") as dst:
            for line in sort.stdout:
                i, j = map(int, line.split())
                if not (0 <= i < n and 0 <= j < n and last < (i, j)):
                    raise ValueError(f"{text}: invalid or duplicate pair")
                dst.write(struct.pack("<II", i, j))
                last = i, j
        if sort.wait() or output.stat().st_size != count * 8:
            raise ValueError(f"{text}: CPU export failed")


def replay(args, row, work, binary, cpu, envs):
    name = row["graph"]
    folder = args.out / name
    folder.mkdir()
    inputs, case, opts = PAIR["prepare"](name, work)
    if any(v != row[k] for k, v in inputs.items()):
        raise ValueError(f"{name}: input changed")
    probe = [binary, *opts]
    gpu_env = envs["gpu"]
    census = subprocess.check_output(probe, env=dict(gpu_env, CFRA_INPUT_CENSUS="1"), text=True)
    (folder / "census.txt").write_text(census)
    (labels, entries, width), = re.findall(r"^Census (\d+) (\d+) (\d+)$", census, re.M)
    offsets = int(labels) * (inputs["vertices"] + 1) * int(width)
    result = dict(graph=name, nonempty_labels=int(labels), entries=int(entries),
                  index_bytes=int(width), input_offsets_bytes=offsets)
    print(name, "offsets", offsets, flush=True)
    cpu_info, gpu_info = (row["variants"][k] for k in ("cpu", "gpu"))
    if not cpu_info["completed"] and args.retry:
        print(name, "retry CPU", flush=True)
        command = ([cpu, "-t", "-a", "CFL_adv", "-efbl", "-c", case], args.cfg, envs["cpu"])
        cpu_info = PAIR["measure"]("cpu", command, folder / "retry", args, inputs)
        result["retry"] = cpu_info
    paths = []
    if cpu_info["completed"] and cpu_info["reference_match"] is not False:
        print(name, "export CPU", flush=True)
        pairs = work / "cpu"
        pairs.mkdir()
        cmd = [TOOLS / "pairs_extractor", "-c", case, "-o", pairs]
        rec, _ = PAIR["launch"](cmd, ROOT, envs["cpu"], folder / "cpu", args, True)
        result["cpu_export"] = rec
        if rec["exit_code"] == 0:
            text, = pairs.iterdir()
            result["cpu_text_sha256"] = sha(text)
            path = folder / "cpu.bin"
            canonical(text, path, inputs["vertices"], cpu_info["pairs"])
            paths.append(path)
    if gpu_info["completed"] and gpu_info["reference_match"] is not False:
        print(name, "export GPU", flush=True)
        path = folder / "gpu.bin"
        rec, _ = PAIR["launch"](probe, ROOT, dict(gpu_env, CFRA_PAIRS=str(path)), folder / "gpu", args, False)
        result["gpu_export"] = rec
        if rec["exit_code"] == 0:
            if path.stat().st_size != gpu_info["pairs"] * 8:
                raise ValueError(f"{name}: incomplete GPU export")
            paths.append(path)
    result["exports"] = {p.stem: sha(p) for p in paths}
    if paths and inputs["expected"] is not None:
        ref = verify(name, inputs["grammar"], inputs["expected"], paths, TOOLS / "check-large-reference")
        result["reference_sha256"] = ref["answer_sha256"]
    if len(set(result["exports"].values())) > 1:
        raise ValueError(f"{name}: exports differ")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfg", type=Path, required=True)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--timings", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--retry", action="store_true")
    parser.add_argument("--cpu-as-mib", type=int, default=6400)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    args.out = args.out.resolve()
    rows = [json.loads(line) for folder in args.timings
            for line in (folder / "results.jsonl").read_text().splitlines()]
    selected = [r for r in rows if r["pair"] == 0]
    args.graphs = [r["graph"] for r in selected]
    manifest, envs, cpu, _ = PAIR["binaries"](args)
    envs["gpu"].pop("CFRA_INPUT_CENSUS", None)
    for folder in args.timings:
        previous = json.loads((folder / "manifest.json").read_text())
        for key in ("cpu", "gpu", "libraries", "cpu_source", "script_sha256"):
            if previous[key] != manifest[key]:
                raise ValueError(f"{folder}: changed {key}")
    tools = json.loads((HERE / "fastmatrix-product-rows-exact-builds.json").read_text())
    for name, key in [("pairs_extractor", "extractor"), ("check-large-reference", "checker")]:
        if sha(TOOLS / name) != tools[key]:
            raise ValueError(name)
        manifest[key] = tools[key]
    args.out.mkdir(parents=True)
    with TemporaryDirectory() as tmp:
        binary = diagnostic(Path(tmp))
        manifest.update(probe=sha(binary), retry=args.retry,
                        inputs={d.name: sha(d / "results.jsonl") for d in args.timings})
        (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        with (args.out / "results.jsonl").open("x", buffering=1) as log:
            for row in selected:
                with TemporaryDirectory() as work:
                    result = replay(args, row, Path(work), binary, cpu, envs)
                    print(json.dumps(result), file=log)
                    print(row["graph"], "verified", list(result["exports"]), flush=True)


if __name__ == "__main__":
    main()

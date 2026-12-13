"""Measure host phases of an unprofiled CFRA process, separately from paired timings."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = runpy.run_path(str(HERE / "run-cfra.py"))
BUILD = ROOT / "src/cfra/build-gpu-cuda124"


def instrument(directory):
    cmake = BUILD / "CMakeFiles/cfra.dir"
    flags = []
    for line in (cmake / "flags.make").read_text().splitlines():
        if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    code = (ROOT / "src/cfra/src/main.cpp").read_text()
    helper = """
#include <time.h>
static long long now_ns() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC, &t)) std::abort();
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}
"""
    markers = ["int main(int argc, char** argv) {", "CnfGrammar::expand(tmpl, graph.labels());",
               "cuBool_Initialize(init_hints);", "run_cflr_incremental(grammar, graph, true);",
               "cuBool_Finalize();"]
    for i, marker in enumerate(markers):
        if marker not in code:
            raise ValueError(marker)
        code = code.replace(marker, marker + f"\n        stamps[{i}] = now_ns();", 1)
    code = code.replace("int main(", helper + "int main(", 1)
    code = code.replace("stamps[0] =", "long long stamps[5]{}; stamps[0] =", 1)
    code = code.replace("return 0;\n}", 'for (auto t : stamps) std::cerr << t << " "; return 0;\n}')
    source = directory / "main.cpp"
    source.write_text(code)
    obj = directory / "main.o"
    exe = directory / "cfra"
    link = shlex.split((cmake / "link.txt").read_text())
    subprocess.run([link[0], *flags, "-c", source, "-o", obj], check=True)
    link[link.index("CMakeFiles/cfra.dir/src/main.cpp.o")] = str(obj)
    link[link.index("-o") + 1] = str(exe)
    subprocess.run(link, cwd=BUILD, check=True)
    return exe


def main():
    lib = Path(sys.argv[1]).resolve(strict=True)
    env = dict(os.environ, LD_LIBRARY_PATH=str(lib.parent))
    for k in ("LD_PRELOAD", "CFRA_PAIRS"):
        env.pop(k, None)
    cases = {r["graph"]: r for r in map(json.loads, (HERE / "row-cache-lazy-exact.jsonl").read_text().splitlines())}
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        exe = instrument(root)
        if f"libcubool.so => {lib} " not in subprocess.check_output(["ldd", exe], env=env, text=True):
            raise ValueError(lib)
        sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        binary, library = sha(exe), sha(lib)
        for g in ("atom", "django", "luindex", "leela", "arch"):
            folder = root / g
            folder.mkdir()
            args, expected, inputs = RUN["prepare"](g, folder, cases[g]["grammar"])
            if inputs != cases[g]["inputs"]:
                raise ValueError(g)
            for i in range(3):
                start = time.monotonic_ns()
                proc = subprocess.run([exe, "--algo", "incremental", *args], env=env,
                                      capture_output=True, text=True, check=True, timeout=300)
                end = time.monotonic_ns()
                stamps = [start, *map(int, proc.stderr.split()), end]
                if len(stamps) != 7 or stamps != sorted(stamps):
                    raise ValueError(proc.stderr)
                names = ["to_main", "input", "initialize", "solve", "print_finalize", "exit"]
                spans = dict(zip(names, (b-a for a, b in zip(stamps, stamps[1:]))))
                if int(re.search(r"#SEdges: (\d+)", proc.stdout)[1]) != expected:
                    raise ValueError(g)
                analysis = float(re.search(r"AnalysisTime: ([\d.]+)", proc.stdout)[1])
                print(json.dumps(dict(graph=g, run=i+1, inputs=inputs, pairs=expected, exe=binary,
                                      library=library, ns=spans, analysis_s=analysis)), flush=True)


if __name__ == "__main__":
    main()

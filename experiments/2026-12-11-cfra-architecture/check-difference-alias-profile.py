import json
import os
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory


runner = runpy.run_path("experiments/2026-12-11-cfra-architecture/run-cfra.py")
out = Path("data/flpq-all/architecture-2026-12-11/cuda-difference-no-change/aliases").resolve()
out.mkdir(exist_ok=True)
build = Path("src/cfra/build-gpu-cuda124").resolve()
program = out / "aliases.c"
program.write_text(r'''
#define _GNU_SOURCE
#include <stdbool.h>
#include <cubool/cubool.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned long long inplace, total;

cuBool_Status cuBool_Matrix_EWiseMulInverted(cuBool_Matrix result, cuBool_Matrix left,
                                             cuBool_Matrix right, cuBool_Hints hints) {
    static cuBool_Status (*original)(cuBool_Matrix, cuBool_Matrix, cuBool_Matrix, cuBool_Hints);
    if (!original) {
        original = (__typeof__(original))dlsym(RTLD_NEXT, "cuBool_Matrix_EWiseMulInverted");
        if (!original) abort();
    }
    ++total;
    inplace += result == left;
    return original(result, left, right, hints);
}

__attribute__((destructor)) static void report(void) {
    fprintf(stderr, "DIFFERENCE_ALIAS;%llu;%llu\n", inplace, total);
}
''')
library = out / "aliases.so"
subprocess.run(["gcc-13", "-O2", "-shared", "-fPIC", "-I", "src/cfra/cuBool/cubool/include",
                str(program), "-ldl", "-o", str(library)], check=True)
results = {}
for graph, grammar in (("avrora", "java_points_to.cnf"), ("leela", "aa.cnf"),
                       ("airflow", "prov_derivation.cnf")):
    directory = out / graph
    directory.mkdir()
    with TemporaryDirectory() as work:
        solver_args, expected, hashes = runner["prepare"](graph, Path(work), grammar)
        env = dict(os.environ, LD_LIBRARY_PATH=str(build / "cuBool/cubool"), LD_PRELOAD=str(library))
        env.pop("CFRA_PAIRS", None)
        run = subprocess.run([str(build / "cfra"), *solver_args, "--algo", "incremental"],
                             env=env, text=True, capture_output=True, check=True, timeout=600)
        (directory / "stdout").write_text(run.stdout)
        (directory / "stderr").write_text(run.stderr)
    if f"#SEdges: {expected}\n" not in run.stdout:
        raise ValueError(f"{graph}: incorrect result")
    inplace, total = map(int, re.search(r"^DIFFERENCE_ALIAS;(\d+);(\d+)$", run.stderr, re.MULTILINE).groups())
    results[graph] = dict(inplace=inplace, total=total, pairs=expected, inputs=hashes)
    print(graph, results[graph], flush=True)
(out / "results.json").write_text(json.dumps(results, indent=2) + "\n")

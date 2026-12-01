"""Compare complete start-symbol relations for the matched count metadata builds."""
import csv
import json
import os
from pathlib import Path
import runpy
import shlex
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
out = Path(sys.argv[1]).resolve()
out.mkdir()
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
manifest = json.loads((data / "gpu-pack-count-meta-head-build/manifest.json").read_text())
cases = {"luindex": "java_points_to.cnf", "avrora": "java_points_to.cnf",
         "xz": "aa.cnf", "jsonpath": "name_resolution.cnf"}
with (data / "6.0.0/reachable_pairs.csv").open(newline="", encoding="utf-8-sig") as file:
    expected = {(r["graph"], r["grammar"]): int(r["num_reachable_pairs"])
                for r in csv.DictReader(file) if cases.get(r["graph"]) == r["grammar"]
                and r["query_class"] == "cfpq"}
with TemporaryDirectory() as work:
    work = Path(work)
    binaries = {}
    for variant, hashes in manifest["builds"].items():
        runner["verify_hashes"](hashes)
        build = root / f"build/gpu-pack-count-meta-head-{variant}"
        source = build.with_name(build.name + "-src") / "src/incremental_algo/incremental_algo.cpp"
        code = source.read_text()
        anchor = "    result.start_nvals  = M.nvals_of(grammar.start_symbol());"
        assert code.count(anchor) == 1
        code = "#include <cstdlib>\n#include <fstream>\n" + code.replace(anchor, anchor + """
    if (result.start_nvals) {
        auto count = static_cast<cuBool_Index>(result.start_nvals);
        std::vector<cuBool_Index> rows(count), cols(count);
        CB_CHECK(cuBool_Matrix_ExtractPairs(M.get(grammar.start_symbol()), rows.data(), cols.data(), &count));
        if (count != result.start_nvals)
            throw std::runtime_error("Pair count changed during extraction");
        std::ofstream pairs(std::getenv("CFRA_RELATION_PATH"), std::ios::binary);
        for (cuBool_Index i = 0; i < count; ++i) {
            pairs.write(reinterpret_cast<const char*>(&rows[i]), sizeof(rows[i]));
            pairs.write(reinterpret_cast<const char*>(&cols[i]), sizeof(cols[i]));
        }
        pairs.flush();
        if (!pairs)
            throw std::runtime_error("Failed to write relation");
    }
""")
        generated = work / f"{variant}.cpp"
        generated.write_text(code)
        flags = []
        for line in (build / "CMakeFiles/cfra.dir/flags.make").read_text().splitlines():
            if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
                flags += shlex.split(line.split("=", 1)[1])
        obj, binary = work / f"{variant}.o", work / variant
        subprocess.run(["g++-13", *flags, "-I" + str(source.parent), "-c", str(generated),
                        "-o", str(obj)], cwd=build, timeout=180, check=True)
        link = shlex.split((build / "CMakeFiles/cfra.dir/link.txt").read_text())
        link[link.index("-o") + 1] = str(binary)
        link[link.index("CMakeFiles/cfra.dir/src/incremental_algo/incremental_algo.cpp.o")] = str(obj)
        subprocess.run(link, cwd=build, timeout=180, check=True)
        binaries[variant] = (binary, build / "cuBool/cubool")
    with (out / "results.jsonl").open("w", buffering=1) as summary:
        failed = False
        for graph, query in cases.items():
            graph_work = work / graph
            graph_work.mkdir()
            path, grammars = runner["prepare"](data / f"6.0.0/graph/{graph}.tar.gz", graph, {query}, graph_work)
            relations = {}
            row = dict(graph=graph, expected=expected[graph, query], graph_sha256=runner["sha256"](path),
                       grammar_sha256=runner["sha256"](grammars[query]), variants={})
            for variant, (binary, library) in binaries.items():
                stem = out / f"{graph}-{variant}"
                pairs = stem.with_suffix(".bin")
                env = dict(os.environ, LD_LIBRARY_PATH=str(library), CFRA_RELATION_PATH=str(pairs))
                env.pop("LD_PRELOAD", None)
                print("START", graph, variant, flush=True)
                with stem.with_suffix(".stdout").open("wb") as stdout, stem.with_suffix(".stderr").open("wb") as stderr:
                    try:
                        rc = subprocess.run([str(binary), "--graph", str(path), "--grammar",
                                             str(grammars[query]), "--algo", "incremental"],
                                            env=env, stdout=stdout, stderr=stderr, timeout=1200).returncode
                    except subprocess.TimeoutExpired:
                        rc = "timeout"
                if rc == 0 and pairs.is_file():
                    entries = list(struct.iter_unpack("=II", pairs.read_bytes()))
                    relations[variant] = set(entries)
                    row["variants"][variant] = dict(exit=rc, records=len(entries), unique=len(relations[variant]))
                else:
                    row["variants"][variant] = dict(exit=rc)
            row["equal"] = (len(relations) == 2 and relations["baseline"] == relations["trial"]
                            and all(r.get("records") == r.get("unique") == row["expected"]
                                    for r in row["variants"].values()))
            failed |= not row["equal"]
            print(json.dumps(row), file=summary)
            print(json.dumps(row), flush=True)
raise SystemExit(int(failed))

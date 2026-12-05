import hashlib
import json
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
out = Path(sys.argv[1]).resolve()
timer = data / "matrix-timing-night/cubool-timer.so"
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
after_difference = "--csr-difference" in sys.argv[2:]
after_union = "--disjoint-union" in sys.argv[2:]
if after_difference and after_union:
    raise SystemExit("Select only one build")
experiment = ("disjoint-union" if after_union else
              "csr-difference" if after_difference else "empty-size-read")
build = root / "build" / f"gpu-mxm-{experiment}"
manifest = json.loads((data / f"mxm-{experiment}-relations/manifest.json").read_text())
hashes = manifest["builds"]["trial"]
runner["verify_hashes"](hashes)
out.mkdir(parents=True)
grammar = "c_alias.cnf"
report = {"builds": hashes, "timer_sha256": hashlib.sha256(timer.read_bytes()).hexdigest(), "graphs": []}


def build_union_probe(work):
    source = root / "src/cfra/src/incremental_algo/incremental_algo.cpp"
    code = subprocess.check_output(
        ["git", "-C", str(root), "show", f"{manifest['source_commit']}:{source.relative_to(root)}"],
        text=True)
    for label, inputs in (("commit_delta", "ma, dm"), ("simple_rule", "ta, dmb")):
        hints = "hints" if label == "commit_delta" and after_union else "CUBOOL_HINT_NO"
        anchor = f"CB_CHECK(cuBool_Matrix_EWiseAdd(merged, {inputs}, {hints}));"
        if code.count(anchor) != 1:
            raise ValueError(f"Missing unique union site {label}")
        left, right = inputs.split(", ")
        code = code.replace(anchor, f'''cuBool_Index union_left, union_right, union_result;
            CB_CHECK(cuBool_Matrix_Nvals({left}, &union_left));
            CB_CHECK(cuBool_Matrix_Nvals({right}, &union_right));
            const auto union_start = std::chrono::steady_clock::now();
            {anchor}
            const auto union_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - union_start).count();
            CB_CHECK(cuBool_Matrix_Nvals(merged, &union_result));
            std::fprintf(stderr, "UNION {label} %d %u %u %u %lld\\n", iter,
                union_left, union_right, union_result, static_cast<long long>(union_ns));''')
    generated, obj, binary = (work / name for name in ("union.cpp", "union.o", "union-probe"))
    generated.write_text("#include <cstdio>\n" + code)
    flags = []
    for line in (build / "CMakeFiles/cfra.dir/flags.make").read_text().splitlines():
        if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    subprocess.run(["g++-13", *flags, "-I" + str(source.parent), "-c", str(generated),
                    "-o", str(obj)], cwd=build, check=True, timeout=180)
    link = shlex.split((build / "CMakeFiles/cfra.dir/link.txt").read_text())
    link[link.index("-o") + 1] = str(binary)
    link[link.index("CMakeFiles/cfra.dir/src/incremental_algo/incremental_algo.cpp.o")] = str(obj)
    subprocess.run(link, cwd=build, check=True, timeout=180)
    report["union_probe_sha256"] = runner["sha256"](binary)
    return binary


for name, expected in (("arch", 5339563), ("apache", 92806768)):
    print("START", name, flush=True)
    with tempfile.TemporaryDirectory() as working:
        graph, grammars = runner["prepare"](data / f"6.0.0/graph/{name}.tar.gz", name, {grammar}, Path(working))
        stdout, stderr = out / f"{name}.stdout", out / f"{name}.stderr"
        binary = build_union_probe(Path(working)) if (after_difference or after_union) and name == "arch" else build / "cfra"
        result = runner["run_case"](
            [str(binary), "--graph", str(graph), "--grammar", str(grammars[grammar]), "--algo", "incremental"],
            expected, 1200, stdout, stderr, build, timer)
        phases = {}
        union_sites = {}
        for line in stderr.read_text(errors="replace").splitlines():
            if line.startswith("CUBOOL;"):
                _, api, calls, ns = line.split(";")
                phases[api] = {"calls": int(calls), "ns": int(ns)}
            if line.startswith("UNION "):
                _, site, iteration, left, right, result_size, ns = line.split()
                group = "first_iteration" if int(iteration) == 1 else "later_iterations"
                stats = union_sites.setdefault(site, {}).setdefault(group, dict(
                    calls=0, ns=0, disjoint=0, disjoint_ns=0, nonempty_disjoint=0, nonempty_disjoint_ns=0,
                    left_nvals=0, right_nvals=0, result_nvals=0))
                left, right, result_size, ns = map(int, (left, right, result_size, ns))
                stats["calls"] += 1
                stats["ns"] += ns
                stats["left_nvals"] += left
                stats["right_nvals"] += right
                stats["result_nvals"] += result_size
                if left + right == result_size:
                    stats["disjoint"] += 1
                    stats["disjoint_ns"] += ns
                    if left and right:
                        stats["nonempty_disjoint"] += 1
                        stats["nonempty_disjoint_ns"] += ns
        status, reason, actual, seconds = result
        entry = dict(graph=name, grammar=grammar, status=status, reason=reason,
                     expected=expected, actual=actual, seconds=seconds,
                     inputs={path.name: runner["sha256"](path) for path in (graph, grammars[grammar])},
                     matrix_timing=phases)
        if binary.name == "union-probe":
            calls = sum(stats["calls"] for groups in union_sites.values() for stats in groups.values())
            if calls != phases["cuBool_Matrix_EWiseAdd"]["calls"]:
                raise ValueError("Union site counts differ from the API profiler")
            entry["union_sites"] = union_sites
        report["graphs"].append(entry)
        (out / "timings.json").write_text(json.dumps(report, indent=2) + "\n")
        print(name, result, phases, flush=True)
if any(g["status"] != "pass" or not g["matrix_timing"] for g in report["graphs"]):
    raise SystemExit(1)

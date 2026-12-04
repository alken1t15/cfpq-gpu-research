"""Profile host-side waits in cuBool SpGEMM using one diagnostic build."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
output = data / "mxm-wait-breakdown"
build = root / "build/gpu-mxm-wait-breakdown"
source = build.with_name(build.name + "-src") / "src/cfra"
nvtx = Path("/opt/nvidia/nsight-systems/2026.1.3/target-linux-x64/nvtx/include")
detail = "cuBool/deps/nsparse-um/include/nsparse/detail/"
mxm_scope = "mxm.total"
sites = {
    detail + "count_nz.h": {
        "mxm.count.counters": "    container_t<index_type> products_per_row(n_rows + 1, 0);",
        "mxm.count.metadata_buffer": "    bin_metadata.resize(2 * bin_count);",
        "mxm.count.permutation_buffer": "    container_t<index_type> permutation_buffer(n_rows);",
        "mxm.count.bin_metadata": "    const thrust::host_vector<index_type> host_metadata = bin_metadata;",
        "mxm.count.device_barrier": "    cudaDeviceSynchronize();",
        "mxm.count.csr_scan": """    thrust::exclusive_scan(products_per_row.begin(), products_per_row.end(),
                           products_per_row.begin());""",
    },
    detail + "fill_nz.h": {
        "mxm.fill.read_size": "    const index_type values_count = count.row_index.back();",
        "mxm.fill.output_buffer": "    container_t<index_type> col_idx(values_count, std::numeric_limits<index_type>::max());",
    },
}
cases = {"avrora": ("java_points_to.cnf", 21532), "jsonpath": ("name_resolution.cnf", 59764)}
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))


def configure():
    output.mkdir()
    source.parents[1].mkdir()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    archive = subprocess.check_output(["git", "archive", commit, "src/cfra"], cwd=root)
    subprocess.run(["tar", "-xf", "-", "-C", source.parents[1]], input=archive, check=True)
    for name, markers in sites.items():
        path = source / name
        code = path.read_text()
        for label, statement in markers.items():
            if code.count(statement) != 1:
                raise ValueError(f"{label} anchor does not uniquely match")
            code = code.replace(statement, f'    nvtxRangePushA("{label}");\n{statement}\n    nvtxRangePop();')
        path.write_text("#include <nvtx3/nvToolsExt.h>\n" + code)
    path = source / "cuBool/cubool/sources/cuda/cuda_matrix_multiply.cu"
    code = path.read_text()
    anchor = "        nsparse::spgemm_functor_t<bool, index, DeviceAlloc<index>> spgemmFunctor;"
    if code.count(anchor) != 1:
        raise ValueError("Unexpected SpGEMM entry point")
    path.write_text("#include <nvtx3/nvtx3.hpp>\n" +
                    code.replace(anchor, f'        nvtx3::scoped_range range{{"{mxm_scope}"}};\n{anchor}'))
    command = [
        "cmake", "-S", str(source), "-B", str(build), "-DCMAKE_BUILD_TYPE=Release",
        "-DCMAKE_C_COMPILER=gcc-13", "-DCMAKE_CXX_COMPILER=g++-13",
        "-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc",
        "-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11", "-DCMAKE_CUDA_ARCHITECTURES=86",
        f"-DCMAKE_CUDA_FLAGS=-I{nvtx}", "-DCUBOOL_WITH_CUDA=ON",
        "-DCUBOOL_WITH_SEQUENTIAL=OFF", "-DCUBOOL_BUILD_TESTS=OFF", "-DCUBOOL_COPY_TO_PY_PACKAGE=OFF",
    ]
    with (output / "build.log").open("wb") as log:
        for step in (command, ["cmake", "--build", str(build), "-j2"]):
            subprocess.run(step, stdout=log, stderr=subprocess.STDOUT, timeout=1200, check=True)
    hashes = {str(path.relative_to(root)): runner["sha256"](path)
              for path in (build / "cfra", build / "cuBool/cubool/libcubool.so")}
    (output / "build.json").write_text(json.dumps({
        "source_commit": commit, "archive_sha256": hashlib.sha256(archive).hexdigest(),
        "configure": command, "builds": hashes,
    }, indent=2) + "\n")


def summarize(database):
    summary = defaultdict(lambda: {"calls": 0, "ns": 0})
    with sqlite3.connect(database) as db:
        ranges_sql = """
            SELECT e.globalTid, e.start, e.end, coalesce(e.text, s.value) AS label
            FROM NVTX_EVENTS e LEFT JOIN StringIds s ON s.id=e.textId
            WHERE e.end IS NOT NULL AND e.endGlobalTid IS NULL
            AND coalesce(e.text, s.value) LIKE 'mxm.%' AND (coalesce(e.text, s.value)=?)=?
            ORDER BY e.globalTid, e.start
        """
        sites, scopes = [iter(db.execute(ranges_sql, (mxm_scope, outer))) for outer in (0, 1)]
        site, scope = next(sites, None), next(scopes, None)
        api_sql = """
            SELECT r.globalTid, r.start, r.end, s.value
            FROM CUPTI_ACTIVITY_KIND_RUNTIME r JOIN StringIds s ON s.id=r.nameId
            WHERE s.value LIKE 'cuda%Synchronize%' OR s.value LIKE 'cudaMemcpy%'
               OR s.value LIKE 'cudaMalloc%' OR s.value LIKE 'cudaFree%'
            ORDER BY r.globalTid, r.start
        """
        for thread, start, end, api in db.execute(api_sql):
            while site and (site[0] < thread or (site[0] == thread and site[2] <= start)):
                site = next(sites, None)
            while scope and (scope[0] < thread or (scope[0] == thread and scope[2] <= start)):
                scope = next(scopes, None)
            labels = ["program.total"]
            if scope and scope[0] == thread and scope[1] <= start and end <= scope[2]:
                labels.append(mxm_scope)
                if site and site[0] == thread and site[1] <= start and end <= site[2]:
                    labels.append(site[3])
                else:
                    labels.append("mxm.other")
            for label in labels:
                row = summary[label, api]
                row["calls"] += 1
                row["ns"] += end - start
    if not any(site == "mxm.count.csr_scan" for site, api in summary):
        raise RuntimeError("No API calls matched the CSR scan range")
    return [{"site": site, "api": api, **row}
            for (site, api), row in sorted(summary.items(), key=lambda item: -item[1]["ns"])]


def profile(graph_name):
    query, expected = cases[graph_name]
    metadata = json.loads((output / "build.json").read_text())
    runner["verify_hashes"](metadata["builds"])
    out = output / graph_name
    out.mkdir()
    env = dict(os.environ, LD_LIBRARY_PATH=str(build / "cuBool/cubool"))
    env.pop("LD_PRELOAD", None)
    with TemporaryDirectory() as work:
        graph, grammars = runner["prepare"](
            data / f"6.0.0/graph/{graph_name}.tar.gz", graph_name, {query}, Path(work))
        grammar = grammars[query]
        command = ["nsys", "profile", "--trace=cuda,nvtx", "--sample=none", "--cpuctxsw=none",
                   f"--output={out / 'cuda'}", str(build / "cfra"), "--graph", str(graph),
                   "--grammar", str(grammar), "--algo", "incremental"]
        (out / "manifest.json").write_text(json.dumps({
            **metadata, "trace": command, "expected": expected,
            "inputs": {path.name: runner["sha256"](path) for path in (graph, grammar)},
        }, indent=2) + "\n")
        with (out / "cuda.stdout").open("wb") as stdout, (out / "cuda.stderr").open("wb") as stderr:
            subprocess.run(command, env=env, stdout=stdout, stderr=stderr, timeout=2700, check=True)
        if f"#SEdges: {expected}" not in (out / "cuda.stdout").read_text().splitlines():
            raise RuntimeError(f"Unexpected answer for {graph_name}")
    database = out / "cuda.sqlite"
    subprocess.run(["nsys", "export", "--type=sqlite", f"--output={database}",
                    str(out / "cuda.nsys-rep")], timeout=2700, check=True)
    report = summarize(database)
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    for row in report:
        if "Synchronize" in row["api"]:
            print(graph_name, row, flush=True)


if __name__ == "__main__":
    for task in sys.argv[1:]:
        if task == "build":
            configure()
        else:
            profile(task)

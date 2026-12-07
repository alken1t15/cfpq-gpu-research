"""Compare complete start-symbol relations for matched CUDA builds."""
import csv
import filecmp
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

root = Path(__file__).resolve().parents[2]
data = root / "data/flpq-all"
out = Path(sys.argv[1]).resolve()
out.mkdir()
runner = runpy.run_path(str(root / "scripts/check-gpu-flpq-data.py"))
filter_graph = next((graph for graph in ("avrora", "luindex")
                     if f"--{graph}-filter" in sys.argv[2:]), None)
filter_trial = filter_graph is not None
stream_trial = "--lazy-streams" in sys.argv[2:]
large_row_fix = "--large-row-fix" in sys.argv[2:]
count_safety = "--count-safety" in sys.argv[2:]
merge_avrora = "--merge-metadata-avrora" in sys.argv[2:]
merge_metadata = "--merge-metadata" in sys.argv[2:] or merge_avrora
csr_difference = "--csr-difference" in sys.argv[2:]
disjoint_union = "--disjoint-union" in sys.argv[2:]
direct_small_bin = "--direct-small-bin" in sys.argv[2:]
large_row_counter = "--large-row-counter" in sys.argv[2:]
shared_count_allocation = "--shared-count-allocation" in sys.argv[2:]
return_support = "--return-support" in sys.argv[2:]
name_push_support = "--name-push-support" in sys.argv[2:]
name_push_reverse = name_push_support and "--jsonpath-reverse" in sys.argv[2:]
name_push_other = name_push_support and "--other-regressions" in sys.argv[2:]
streamed_export = (csr_difference or disjoint_union or direct_small_bin or large_row_counter
                   or shared_count_allocation or return_support or name_push_support)
empty_size_read = "--empty-size-read" in sys.argv[2:]
empty_csr_scan = "--empty-csr-scan" in sys.argv[2:]
empty_product = "--empty-product" in sys.argv[2:]
estimate_subwarp = "--estimate-subwarp" in sys.argv[2:]
permutation_jsonpath = "--permutation-jsonpath" in sys.argv[2:]
permutation_no_init = "--permutation-no-init" in sys.argv[2:] or permutation_jsonpath
reuse_mxm_bins = "--reuse-mxm-bins" in sys.argv[2:]
small_bin_scan = "--small-bin-scan" in sys.argv[2:]
load_filter = "--integrated-load-filter" in sys.argv[2:]
all_filters = "--integrated-all-filters" in sys.argv[2:]
total_filters = "--benchmark-all-filters" in sys.argv[2:]
both_store_filters = "--integrated-both-store-filters" in sys.argv[2:]
store_filter = ("--integrated-store-filter" in sys.argv[2:] or both_store_filters or load_filter
                or all_filters or total_filters)
right_load_graph = next((graph for graph in ("avrora", "luindex")
                         if f"--{graph}-right-load" in sys.argv[2:]), None)
right_load = right_load_graph is not None
left_load_graph = next((graph for graph in ("avrora", "luindex")
                        if f"--{graph}-left-load" in sys.argv[2:]), None)
left_load = left_load_graph is not None
filter_build_name = "gpu-cfra-both-store-filters" if both_store_filters or right_load else "gpu-cfra-store-filter"
if load_filter or left_load:
    filter_build_name = "gpu-cfra-load-filter"
if all_filters or total_filters:
    filter_build_name = "gpu-cfra-all-filters"
right_store_graph = next((graph for graph in ("avrora", "luindex")
                          if f"--{graph}-right-store" in sys.argv[2:]), None)
right_store = right_store_graph is not None
cases = {"luindex": "java_points_to.cnf", "avrora": "java_points_to.cnf",
         "xz": "aa.cnf", "jsonpath": "name_resolution.cnf"}
if sum((stream_trial, filter_trial, large_row_fix, count_safety, merge_metadata, small_bin_scan,
        reuse_mxm_bins, permutation_no_init, estimate_subwarp, empty_product, empty_csr_scan, empty_size_read,
        csr_difference, disjoint_union, direct_small_bin, large_row_counter, shared_count_allocation, return_support, name_push_support,
        store_filter, right_store, right_load, left_load)) > 1:
    raise SystemExit("Select only one experiment")
if stream_trial:
    manifest = json.loads((out.parent / "lazy-streams-build/manifest.json").read_text())
    cases = {graph: cases[graph] for graph in ("xz", "luindex", "avrora")}
elif filter_trial:
    hashes = json.loads((data / "gpu-pack-count-meta-integrated/manifest.json").read_text())["builds"]["integrated"]
    manifest = {"builds": {"baseline": hashes, "trial": hashes}}
    cases = {filter_graph: cases[filter_graph]}
elif large_row_fix:
    hashes = json.loads((data / "lazy-streams-build/manifest.json").read_text())["builds"]["trial"]
    fixed_build = root / "build/gpu-large-row-fix"
    fixed_paths = (fixed_build / "cfra", fixed_build / "cuBool/cubool/libcubool.so")
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path) for path in fixed_paths
    }}}
    cases = {graph: cases[graph] for graph in ("xz", "luindex", "avrora")}
elif csr_difference:
    builds = {"baseline": root / "build/gpu-mxm-empty-size-read",
              "trial": root / "build/gpu-mxm-csr-difference"}
    hashes = json.loads((data / "mxm-empty-size-read-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {"apache": "c_alias.cnf", "arch": "c_alias.cnf"}
elif disjoint_union:
    builds = {"baseline": root / "build/gpu-mxm-csr-difference",
              "trial": root / "build/gpu-mxm-disjoint-union"}
    hashes = json.loads((data / "mxm-csr-difference-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {"arch": "c_alias.cnf", "apache": "c_alias.cnf"}
elif direct_small_bin:
    builds = {"baseline": root / "build/gpu-mxm-disjoint-union",
              "trial": root / "build/gpu-mxm-direct-small-bin"}
    hashes = json.loads((data / "mxm-disjoint-union-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {"jiaozi": "name_resolution.cnf", "avrora": cases["avrora"],
             "luindex": cases["luindex"], "jsonpath": cases["jsonpath"]}
elif name_push_support:
    builds = {"baseline": root / "build/gpu-return-support",
              "trial": root / "build/gpu-name-push-support"}
    hashes = json.loads((data / "return-support-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {variant: {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (build / "cfra", build / "cuBool/cubool/libcubool.so")
    } if variant == "trial" else hashes for variant, build in builds.items()}}
    cases = {"jiaozi": "name_resolution.cnf", "xz": cases["xz"], "leela": "aa.cnf",
             "jsonpath": cases["jsonpath"]}
    if name_push_reverse:
        cases = {"jsonpath": cases["jsonpath"]}
    if name_push_other:
        cases = {"apache": "c_alias.cnf", "unigraph_3": "unigraph_3.cnf"}
elif return_support:
    builds = {"baseline": root / "build/gpu-mxm-shared-count-allocation",
              "trial": root / "build/gpu-return-support"}
    hashes = json.loads((data / "mxm-shared-count-allocation-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {"xz": cases["xz"], "leela": "aa.cnf"}
elif shared_count_allocation:
    builds = {"baseline": root / "build/gpu-mxm-large-row-counter",
              "trial": root / "build/gpu-mxm-shared-count-allocation"}
    hashes = json.loads((data / "mxm-large-row-counter-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {"jiaozi": "name_resolution.cnf", "leela": "aa.cnf", "xz": cases["xz"]}
elif large_row_counter:
    builds = {"baseline": root / "build/gpu-mxm-direct-small-bin", "trial": root / "build/gpu-mxm-large-row-counter"}
    hashes = json.loads((data / "mxm-direct-small-bin-relations/manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {"unigraph_3": "unigraph_3.cnf", "xz": cases["xz"], "leela": "aa.cnf"}
elif empty_csr_scan or empty_size_read:
    baseline_build = "gpu-mxm-empty-csr-scan" if empty_size_read else "gpu-mxm-empty-product"
    trial_build = "gpu-mxm-empty-size-read" if empty_size_read else "gpu-mxm-empty-csr-scan"
    builds = {"baseline": root / "build" / baseline_build,
              "trial": root / "build" / trial_build}
    baseline_report = "mxm-empty-csr-scan-relations" if empty_size_read else "mxm-empty-product-relations"
    hashes = json.loads((data / baseline_report / "manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {graph: cases[graph] for graph in ("avrora", "luindex", "jsonpath")}
elif estimate_subwarp or empty_product:
    baseline_build = "gpu-mxm-estimate-subwarp" if empty_product else "gpu-mxm-permutation-no-init"
    trial_build = "gpu-mxm-empty-product" if empty_product else "gpu-mxm-estimate-subwarp"
    builds = {"baseline": root / "build" / baseline_build,
              "trial": root / "build" / trial_build}
    baseline_report = "mxm-estimate-subwarp-relations" if empty_product else "mxm-permutation-no-init-relations"
    hashes = json.loads((data / baseline_report / "manifest.json").read_text())["builds"]["trial"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    cases = {graph: cases[graph] for graph in ("avrora", "luindex", "jsonpath")}
elif reuse_mxm_bins or permutation_no_init:
    baseline_build = "gpu-mxm-reuse-bins" if permutation_no_init else "gpu-mxm-small-bin-scan"
    trial_build = "gpu-mxm-permutation-no-init" if permutation_no_init else "gpu-mxm-reuse-bins"
    builds = {"baseline": root / "build" / baseline_build,
              "trial": root / "build" / trial_build}
    if permutation_no_init:
        hashes = json.loads((data / "mxm-reuse-bins-relations/manifest.json").read_text())["builds"]["trial"]
    else:
        hashes = json.loads((data / "gpu-mxm-small-bin-scan/manifest.json").read_text())["builds"]["integrated"]
    manifest = {"builds": {"baseline": hashes, "trial": {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (builds["trial"] / "cfra", builds["trial"] / "cuBool/cubool/libcubool.so")
    }}}
    selected = ("luindex", "avrora", "jsonpath")
    if permutation_no_init:
        selected = ("jsonpath",) if permutation_jsonpath else ("avrora", "luindex")
    cases = {graph: cases[graph] for graph in selected}
elif small_bin_scan:
    builds = {"baseline": root / "build/gpu-cfra-integrated-merge-metadata",
              "trial": root / "build/gpu-mxm-small-bin-scan"}
    manifest = {"builds": {variant: {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (build / "cfra", build / "cuBool/cubool/libcubool.so")
    } for variant, build in builds.items()}}
    cases = {graph: cases[graph] for graph in ("luindex", "avrora")}
elif count_safety or merge_metadata:
    baseline, trial = ("gpu-cfra-all-filters", "gpu-mxm-merge-metadata") if merge_metadata else (
        "gpu-mxm-fill-tile", "gpu-mxm-count-safety")
    builds = {"baseline": root / "build" / baseline, "trial": root / "build" / trial}
    manifest = {"builds": {variant: {
        str(path.relative_to(root)): runner["sha256"](path)
        for path in (build / "cfra", build / "cuBool/cubool/libcubool.so")
    } for variant, build in builds.items()}}
    selected_graph = "avrora" if merge_avrora else "luindex"
    cases = {selected_graph: cases[selected_graph]}
elif store_filter or right_store or right_load or left_load:
    hashes = json.loads((data / filter_build_name / "manifest.json").read_text())["builds"]["integrated"]
    manifest = {"builds": {"baseline": hashes, "trial": hashes}}
    selected_graph = right_store_graph or right_load_graph or left_load_graph
    selected_graphs = (selected_graph,) if selected_graph else ("luindex", "avrora")
    cases = {graph: cases[graph] for graph in selected_graphs}
else:
    manifest = json.loads((data / "gpu-pack-count-meta-head-build/manifest.json").read_text())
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
        if filter_trial:
            build = root / "build/gpu-pack-count-meta-integrated"
        if stream_trial:
            build = root / f"build/gpu-lazy-streams-{variant}"
        if large_row_fix:
            build = fixed_build if variant == "trial" else root / "build/gpu-lazy-streams-trial"
        if count_safety or merge_metadata or small_bin_scan or reuse_mxm_bins or permutation_no_init or estimate_subwarp or empty_product or empty_csr_scan or empty_size_read or streamed_export:
            build = builds[variant]
        if store_filter or right_store or right_load or left_load:
            build = root / "build" / filter_build_name
        uses_working_source = (filter_trial or count_safety or merge_metadata or small_bin_scan
                               or reuse_mxm_bins or permutation_no_init or estimate_subwarp or empty_product or empty_csr_scan or empty_size_read or streamed_export or store_filter or right_store or right_load or left_load
                               or (large_row_fix and variant == "trial"))
        source_root = root / "src/cfra" if uses_working_source else build.with_name(build.name + "-src")
        source = source_root / "src/incremental_algo/incremental_algo.cpp"
        code = source.read_text()
        if return_support and variant == "baseline":
            code = subprocess.check_output(
                ["git", "-C", str(root), "show", "6af21ec:src/cfra/src/incremental_algo/incremental_algo.cpp"],
                text=True)
        if name_push_support and variant == "baseline":
            code = subprocess.check_output(
                ["git", "-C", str(root), "show", "c40a504:src/cfra/src/incremental_algo/incremental_algo.cpp"],
                text=True)
        if disjoint_union and variant == "baseline":
            code = subprocess.check_output(
                ["git", "-C", str(root), "show", "1ff5bdd:src/cfra/src/incremental_algo/incremental_algo.cpp"],
                text=True)
        if left_load:
            relative_source = source.relative_to(root).as_posix()
            code = subprocess.check_output(
                ["git", "show", f"198601c:{relative_source}"], cwd=root, text=True)
            if variant == "trial":
                setup = Path(__file__).with_name("avrora-left-load-setup.inc").read_text()
                check = Path(__file__).with_name("avrora-left-load-check.inc").read_text()
                for anchor, prefix in (
                    ("    int iter = 0;", setup),
                    ("        bool rows_ready = false;", "        bool fth_ready = false;\n"),
                    ("            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), mb, dmc, CUBOOL_HINT_ACCUMULATE));", check),
                    ("    return result;", '    std::cerr << "Filtered " << skipped << " / " << checked << "\\n";\n'),
                ):
                    if code.count(anchor) != 1:
                        raise ValueError(f"Unexpected left load filter anchor: {anchor}")
                    code = code.replace(anchor, prefix + anchor)
                code = "#include <iostream>\n" + code
        if (store_filter and variant == "baseline") or right_load:
            relative_source = source.relative_to(root).as_posix()
            baseline = "fd55c07"
            if all_filters:
                baseline = "198601c"
            elif load_filter or right_load:
                baseline = "367827c"
            elif both_store_filters:
                baseline = "24716f1"
            code = subprocess.check_output(
                ["git", "show", f"{baseline}:{relative_source}"], cwd=root, text=True)
        if right_load and variant == "trial":
            replacements = (
                ('            store_rows.try_emplace(c);', '            store_rows.try_emplace(c);\n'
                 '        if (a.starts_with("Al_load_r_i_") && b == "Al" && c.starts_with("load_r_i_"))\n'
                 '            store_rows.try_emplace(c);'),
                ('    int iter = 0;', '    uint64_t checked = 0, skipped = 0;\n    int iter = 0;'),
                ('            if (b == "Al" && a.starts_with("Al_store_i_")) {',
                 '            const bool load_rule = a.starts_with("Al_load_r_i_") && c.starts_with("load_r_i_");\n'
                 '            if (b == "Al" && (a.starts_with("Al_store_i_") || load_rule)) {'),
                ('                    if (std::none_of(store->second.begin(), store->second.end(),\n'
                 '                                     [&](cuBool_Index row) { return active_columns[row]; }))\n'
                 '                        continue;',
                 '                    checked += load_rule;\n'
                 '                    if (std::none_of(store->second.begin(), store->second.end(),\n'
                 '                                     [&](cuBool_Index row) { return active_columns[row]; })) {\n'
                 '                        skipped += load_rule;\n'
                 '                        continue;\n'
                 '                    }'),
                ('    return result;', '    std::cerr << "Filtered " << skipped << " / " << checked << "\\n";\n'
                 '    return result;'),
            )
            for anchor, replacement in replacements:
                if code.count(anchor) != 1:
                    raise ValueError(f"Unexpected load filter anchor: {anchor}")
                code = code.replace(anchor, replacement)
            code = "#include <iostream>\n" + code
        if right_store and variant == "trial":
            setup = Path(__file__).with_name("avrora-right-store-setup.inc").read_text()
            check = Path(__file__).with_name("avrora-right-store-check.inc").read_text()
            anchor = "            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), dmb, mc, CUBOOL_HINT_ACCUMULATE));"
            assert code.count(anchor) == 1
            code = code.replace("    int iter = 0;", setup + "\n    int iter = 0;")
            code = code.replace("        MatrixStore tmp(n);", "        MatrixStore tmp(n);\n        bool al_ready = false;")
            code = code.replace(anchor, check + "\n" + anchor)
            code = "#include <iostream>\n" + code.replace(
                "    return result;", '    std::cerr << "Filtered " << skipped << " / " << checked << "\\n";\n    return result;')
        if filter_trial and variant == "trial":
            setup = Path(__file__).with_name("avrora-filter.inc").read_text()
            code = "#include <algorithm>\n" + code.replace("    int iter = 0;", setup + "\n    int iter = 0;")
            code = code.replace("        MatrixStore tmp(n);", "        MatrixStore tmp(n);\n        bool rows_ready = false;")
            anchor = "            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), mb, dmc, CUBOOL_HINT_ACCUMULATE));"
            assert code.count(anchor) == 1
            code = code.replace(anchor, """
            auto store = store_columns.find(b);
            if (a.starts_with("st_PTh_i_") && c == "PTh" && store != store_columns.end()
                && !store->second.empty()) {
                if (!rows_ready) {
                    std::fill(active_rows.begin(), active_rows.end(), 0);
                    auto count = DM.nvals_of(c);
                    probe_rows.resize(count);
                    probe_cols.resize(count);
                    CB_CHECK(cuBool_Matrix_ExtractPairs(dmc, probe_rows.data(), probe_cols.data(), &count));
                    for (cuBool_Index i = 0; i < count; ++i) active_rows[probe_rows[i]] = 1;
                    rows_ready = true;
                }
                ++checked;
                if (std::none_of(store->second.begin(), store->second.end(),
                                 [&](cuBool_Index i) { return active_rows[i]; })) {
                    ++skipped;
                    continue;
                }
            }
""" + anchor)
            code = code.replace("    return result;", '    std::cerr << "Filtered " << skipped << " / " << checked << "\\n";\n    return result;')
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
        if streamed_export:
            code = code.replace(
                "            pairs.write(reinterpret_cast<const char*>(&rows[i])",
                """            if (i > 0 && (rows[i] < rows[i - 1] ||
                          (rows[i] == rows[i - 1] && cols[i] <= cols[i - 1])))
                throw std::runtime_error("Relation is not sorted and unique");
            pairs.write(reinterpret_cast<const char*>(&rows[i])""",
            )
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
        runtime_build = builds["baseline"] if return_support or name_push_support else build
        binaries[variant] = (binary, runtime_build / "cuBool/cubool")
    (out / "manifest.json").write_text(json.dumps({
        "builds": manifest["builds"],
        "executables": {variant: runner["sha256"](binary) for variant, (binary, _) in binaries.items()},
        **({"runtime_libcubool": runner["sha256"](binaries["baseline"][1] / "libcubool.so")}
           if return_support or name_push_support else {}),
        "source_commit": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
    }, indent=2))
    with (out / "results.jsonl").open("w", buffering=1) as summary:
        failed = False
        repeated = (filter_trial or stream_trial or right_store or right_load or left_load
                    or total_filters or merge_metadata or small_bin_scan or reuse_mxm_bins or (permutation_no_init and not permutation_jsonpath))
        reverse_trial = estimate_subwarp and "--reverse-order" in sys.argv[2:]
        schedule = [(graph, query, pair) for pair in range(2 if reverse_trial or streamed_export else 3 if repeated else 1)
                    for graph, query in cases.items()
                    if not ((reuse_mxm_bins or direct_small_bin or name_push_support) and graph == "jsonpath")]
        if direct_small_bin or (name_push_support and "jsonpath" in cases):
            schedule.append(("jsonpath", cases["jsonpath"], 0))
        if reuse_mxm_bins:
            schedule.append(("jsonpath", cases["jsonpath"], 0))
        for graph, query, pair in schedule:
            graph_work = work / graph
            graph_work.mkdir(exist_ok=True)
            path, grammars = runner["prepare"](data / f"6.0.0/graph/{graph}.tar.gz", graph, {query}, graph_work)
            relations = {}
            row = dict(graph=graph, expected=expected[graph, query], graph_sha256=runner["sha256"](path),
                       grammar_sha256=runner["sha256"](grammars[query]), variants={}, pair=pair + 1)
            order = tuple(binaries) if (pair + (reverse_trial or name_push_reverse)) % 2 == 0 else tuple(reversed(binaries))
            for variant in order:
                binary, library = binaries[variant]
                stem = out / (f"{graph}-{pair + 1}-{variant}" if repeated or reverse_trial or streamed_export
                              else f"{graph}-{variant}")
                pairs = stem.with_suffix(".bin")
                env = dict(os.environ, LD_LIBRARY_PATH=str(library), CFRA_RELATION_PATH=str(pairs))
                env.pop("LD_PRELOAD", None)
                print("START", graph, variant, flush=True)
                started = time.monotonic()
                with stem.with_suffix(".stdout").open("wb") as stdout, stem.with_suffix(".stderr").open("wb") as stderr:
                    try:
                        rc = subprocess.run([str(binary), "--graph", str(path), "--grammar",
                                             str(grammars[query]), "--algo", "incremental"],
                                            env=env, stdout=stdout, stderr=stderr, timeout=1200).returncode
                    except subprocess.TimeoutExpired:
                        rc = "timeout"
                elapsed = time.monotonic() - started
                if streamed_export and rc == 0 and pairs.is_file():
                    size = pairs.stat().st_size
                    records = size // 8
                    if size % 8:
                        raise ValueError(f"Truncated relation {pairs}")
                    relations[variant] = pairs
                    analysis = re.search(r"^AnalysisTime:\s*([0-9.]+)$",
                                         stem.with_suffix(".stdout").read_text(), re.MULTILINE)
                    if analysis is None:
                        raise ValueError(f"Missing AnalysisTime in {stem}")
                    row["variants"][variant] = dict(exit=rc, records=records, unique=records,
                                                    analysis_seconds=float(analysis[1]))
                elif rc == 0 and pairs.is_file():
                    entries = list(struct.iter_unpack("=II", pairs.read_bytes()))
                    relations[variant] = set(entries)
                    row["variants"][variant] = dict(exit=rc, records=len(entries), unique=len(relations[variant]))
                else:
                    row["variants"][variant] = dict(exit=rc)
                row["variants"][variant]["wall_seconds"] = elapsed
                if (filter_trial or right_store or right_load or left_load) and variant == "trial":
                    match = re.search(r"^Filtered (\d+) / (\d+)$",
                                      stem.with_suffix(".stderr").read_text(), re.MULTILINE)
                    if match:
                        skipped, checked = map(int, match.groups())
                        row["variants"][variant].update(skipped=skipped, checked=checked)
            row["equal"] = (len(relations) == 2 and (
                            filecmp.cmp(relations["baseline"], relations["trial"], shallow=False) if streamed_export
                            else relations["baseline"] == relations["trial"])
                            and all(r.get("records") == r.get("unique") == row["expected"]
                                    for r in row["variants"].values()))
            failed |= not row["equal"]
            print(json.dumps(row), file=summary)
            print(json.dumps(row), flush=True)
raise SystemExit(int(failed))

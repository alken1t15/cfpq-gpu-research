"""Offline regression tests for the CFG_bench launcher (no GPU or graph archives)."""
from pathlib import Path
from types import SimpleNamespace
import csv
import io
import os
import runpy
import sys
import tempfile
import unittest
import json
from unittest.mock import patch

import flpq_bench as bench
import flpq_groups as groups
import flpq_runtime as rt


class TestGpuShortFlags(unittest.TestCase):
    parse = staticmethod(runpy.run_path(str(rt.ROOT / "scripts/run-flpq.py"))["parse_args"])

    def test_equivalent_commands(self):
        examples = [
            ("-Am", "all,middle"), ("-efbl", "empty,format,block,lazy"),
            ("-e -f -b -l", "empty,format,block,lazy"), ("-A -mb", "all,middle,block"),
            ("-AmfblR", "all,middle,format,block,lazy,borrow"), ("-n", "none"),
            ("-eBpsFcdrPSwD", "empty,batch,prefix,share,factor,compact,delta,reuse,project,support,witness,disjoint"),
        ]
        for short, names in examples:
            with self.subTest(short=short):
                common = ["benchmark", "--out", "sample", "--vram"]
                args = self.parse(common + short.split())
                long = self.parse(common + ["--gpu-options", names])
                self.assertEqual(args.gpu_options, names)
                self.assertEqual(bench.adapter_flags(args, "gpu"), bench.adapter_flags(long, "gpu"))
                self.assertEqual(bench.adapter_flags(args, "cpu"), ["-t", "-a", "CFL_adv", "-efbl"])
        self.assertIsNone(self.parse(["test"]).gpu_options)
        self.assertEqual(self.parse(["all", "-Am", "--out", "sample"]).gpu_options, rt.DEFAULT_GPU_OPTIONS)

    def test_invalid_combinations(self):
        for flags in ("-efbl --gpu-options all", "-ee", "-nA", "-Ae", "-m --backend cpu",
                      "-z", "--gpu-options all,empty", "--gpu-options all,middle,middle"):
            with self.subTest(flags=flags), patch("sys.stderr", new_callable=io.StringIO), \
                    self.assertRaises(SystemExit) as error:
                self.parse(["test"] + flags.split())
            self.assertEqual(error.exception.code, 2)


class TestGroups(unittest.TestCase):
    def test_partition_and_control(self):
        opts = runpy.run_path(str(rt.ROOT / "scripts/run-flpq.py"))
        flags = [name for group in groups.GROUPS for name in group]
        self.assertCountEqual(flags, set(opts["GPU_SHORT"]) - {"none", "all"})
        plans = groups.variants()
        self.assertEqual(len(plans), 33)
        self.assertEqual(plans[0]["options"], "none")
        self.assertEqual(plans["Am"]["options"], "all,middle")
        combinations = [frozenset(p["options"].split(",")) for k, p in plans.items() if k != "Am"]
        self.assertEqual(len(set(combinations)), 32)
        self.assertNotIn(frozenset(opts["GPU_BASE"]) | {"middle"}, combinations)
        for i, group in enumerate(groups.GROUPS):
            self.assertEqual(combinations[1 << i], set(group))
        args = opts["parse_args"](["groups", "--dry-run"])
        self.assertEqual((args.backend, args.verify_pairs, args.gpu_grammar), ("gpu", True, "both"))
        with patch("sys.stderr", new_callable=io.StringIO), self.assertRaises(SystemExit):
            opts["parse_args"](["groups", "--dry-run", "-Am"])

    def test_schedule(self):
        tasks = bench.plan(rt.select([]), "gpu", "both", "match")
        self.assertEqual(len(tasks) * len(groups.variants()) * bench.REPEATS, 8250)
        wc = bench.plan(rt.select(["wc"]), "gpu", "both", "match")
        rounds = list(groups.schedule(wc, "wc"))
        self.assertEqual(rounds, list(groups.schedule(wc, "wc")))
        self.assertEqual(len(rounds), 330)
        self.assertEqual(len({(t["mode"], r, k) for t, r, _, k in rounds}), 330)
        order = [(t["mode"], k) for t, _, _, k in rounds]
        self.assertEqual(order[:66], order[66:132][::-1])
        self.assertEqual(order[132:198], order[198:264][::-1])
        for a, b in zip(rounds[::2], rounds[1::2]):
            self.assertEqual(a[3], b[3])
            self.assertNotEqual(a[0]["mode"], b[0]["mode"])

    def test_effects_and_missing_cells(self):
        rows = [dict(graph="g", mode=mode, variant=k, groups=v["groups"], status="ok",
                     mean_s=scale * (0.01 if k == "Am" else (0.75 if k & 1 else 1.0)))
                for mode, scale in (("original", 1), ("rewritten", 0.5))
                for k, v in groups.variants().items()]
        effects, grammar, best = groups.analyze(rows)
        self.assertEqual((len(effects), len(grammar), len(best)), (10, 33, 2))
        self.assertEqual(best[0]["best_variant"], "Am")
        self.assertEqual(effects[0]["alone_saving_pct"], 25)
        self.assertEqual(effects[0]["full_saving_pct"], 25)
        self.assertEqual(effects[0]["mean_saving_s"], 0.25)
        self.assertEqual(effects[1]["mean_saving_s"], 0)
        self.assertEqual(grammar[1]["saving_pct"], 50)
        rows[1].update(mean_s=None, status="timeout")
        effects, grammar, best = groups.analyze(rows)
        self.assertIsNone(effects[0]["alone_saving_pct"])
        self.assertEqual(effects[0]["valid_pairs"], 15)
        self.assertIsNone(grammar[1]["saving_pct"])
        self.assertEqual(best[0]["valid"], 32)

    def test_resume_and_failed_verification(self):
        cases = rt.select(["atom"])
        tasks = bench.plan(cases, "gpu", "both", "match")
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "measurements"
            args = SimpleNamespace(out=out, resume=False, gpu_cfg=Path(temp), gpu_options="all,middle")
            def measure(selected, task, side, repeat, position, config):
                return dict(backend=side, mode=task["mode"], repeat=repeat, status="ok", solver_seconds=0.1)

            def verify(selected, *unused):
                return "coordinate_mismatch" if selected.gpu_options == "none" else "exact"

            meta = dict(sha256={}, schema="cfg-bench-groups-v1", repeats=5, tasks=tasks)
            with patch.object(groups, "manifest", return_value=meta), \
                    patch.object(bench, "preflight", side_effect=lambda a, _: (a.out / "tests").mkdir()), \
                    patch.object(bench, "inputs", return_value={"original": Path("config")}), \
                    patch.object(bench, "measure", side_effect=measure), \
                    patch.object(bench, "verify", side_effect=verify), patch("builtins.print"):
                self.assertFalse(groups.run(args, cases, tasks))
                with (out / "summary.csv").open() as file:
                    summary = list(csv.DictReader(file))
                self.assertEqual(len(summary), 33)
                self.assertEqual(summary[0]["status"], "coordinate_mismatch")
                self.assertEqual(summary[0]["mean_s"], "")
                self.assertEqual(summary[1]["saving_vs_none_pct"], "")
                self.assertEqual(len((out / "grammars.csv").read_text().splitlines()), 1)
                self.assertEqual(len((out / "results.jsonl").read_text().splitlines()), 165)
                import flpq_group_report as report
                cli = runpy.run_path(str(rt.ROOT / "scripts/run-flpq.py"))
                report.render(out, cli["GPU_SHORT"], cli["GPU_BASE"], pdf=False)
                detail = (out / "markdown/atom.md").read_text(encoding="utf-8")
                self.assertIn("coordinate_mismatch", detail)
                self.assertIn("Средняя экономия, с", detail)
                self.assertNotIn("мс", detail)
                self.assertIn("| -Am | контроль | `-Am` |", detail)
                self.assertNotIn("Замена грамматики", detail)
                with (out / "summary.csv").open("a") as summary_file:
                    summary_file.write("changed")
                with self.assertRaisesRegex(ValueError, "changed"):
                    report.load(out)
                args.resume = True
                (out / "manifest.json").write_text("{}")
                with self.assertRaisesRegex(ValueError, "changed"):
                    groups.run(args, cases, tasks)


class TestPlan(unittest.TestCase):
    def test_release_plan_and_overrides(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(rt, "ROOT", Path(temp)), \
                patch.object(rt, "runtime", return_value=Path("release")) as download:
            for selected in (None, "none", "all", "all,block"):
                args = SimpleNamespace(gpu_build=None, gpu_options=selected, resume=False)
                rt.select_runtime(args)
                self.assertEqual((args.gpu_build, args.gpu_options),
                                 (Path("release"), selected or "all,middle"))
            download.reset_mock()
            args = SimpleNamespace(gpu_build=Path("custom"), gpu_options=None)
            rt.select_runtime(args)
            self.assertIsNone(args.gpu_options)
            download.assert_not_called()

    def test_pinned_local_gpu(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(rt, "ROOT", Path(temp)), \
                patch.object(rt, "runtime", return_value=Path("release")):
            args = SimpleNamespace(gpu_build=None, gpu_options=None, resume=False, out=Path(temp))
            rt.select_runtime(args)
            self.assertEqual(args.gpu_build, Path("release"))
            local = rt.ROOT / "build/middle053"
            pins = rt.ROOT / "experiments/2026-12-26-shared-middle/java/manifest.json"
            pins.parent.mkdir(parents=True)
            hashes = {}
            for name in (Path("cfra"), Path("cfra-pairs"), rt.LIBRARY):
                path = local / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(name.name.encode())
                hashes[name.name] = rt.sha(path)
            pins.write_text(json.dumps(dict(sha256=hashes, options={"middle": "all,middle"})))
            rt.select_runtime(args)
            self.assertEqual(args.gpu_build, Path("release"))
            for selected in (None, "all", "none", "all,block"):
                args.gpu_build, args.gpu_options = None, selected
                rt.select_runtime(args)
                self.assertEqual((args.gpu_build, args.gpu_options), (local, selected or "all,middle"))
            args.gpu_build, args.gpu_options = None, None
            (local / rt.LIBRARY).write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                rt.select_runtime(args)
            args.resume = True
            (args.out / "manifest.json").write_text(json.dumps({"sha256": {"gpu": {"cfra": "other"}}}))
            rt.select_runtime(args)
            self.assertEqual((args.gpu_build, args.gpu_options), (Path("release"), "all,middle"))

    def test_shared_flags(self):
        names = ["empty", "format", "lazy", "block"]
        for mask in range(1, 16):
            selected = [i for i in range(4) if mask & (1 << i)]
            args = SimpleNamespace(gpu_options=",".join(names[i] for i in selected), vram=False)
            self.assertEqual(bench.adapter_flags(args, "gpu")[-1], "-" + "".join("eflb"[i] for i in selected))
            self.assertEqual(bench.adapter_flags(args, "cpu")[-1], "-efbl")
        args = SimpleNamespace(gpu_options="all,format,lazy,block", vram=True)
        self.assertEqual(bench.adapter_flags(args, "gpu")[-3:], ["--gpu-options", args.gpu_options, "--vram"])
        args.gpu_options = "lazy,lazy"
        with self.assertRaises(ValueError):
            bench.adapter_flags(args, "gpu")

    def test_catalog(self):
        cases = rt.select([])
        self.assertEqual(len(cases), 40)
        for mode, count, rewrites in (("original", 40, 0), ("rewritten", 40, 10), ("both", 50, 10)):
            tasks = bench.plan(cases, "both", mode, "match")
            self.assertEqual(len(tasks), count)
            self.assertEqual(len({(t["graph"], t["grammar_sha256"]) for t in tasks}), count)
            self.assertEqual(sum(t["mode"] == "rewritten" for t in tasks), rewrites)
            self.assertTrue(all(t["backends"] == ["cpu", "gpu"] for t in tasks))
            self.assertTrue(all(t["pairs_sha256"] for t in tasks))
        self.assertEqual(bench.FLAGS["cpu"], ["-t", "-a", "CFL_adv", "-efbl"])
        self.assertEqual(bench.FLAGS["gpu"], ["-t", "-a", "CFRA_gpu"])

    def test_unmatched_modes_stay_separate(self):
        tasks = bench.plan(rt.select(["luindex"]), "both", "original", "rewritten")
        self.assertEqual([t["backends"] for t in tasks], [["gpu"], ["cpu"]])
        self.assertNotEqual(tasks[0]["grammar_sha256"], tasks[1]["grammar_sha256"])
        self.assertEqual(tasks[0]["graph_sha256"], tasks[1]["graph_sha256"])

    def test_alternation(self):
        tasks = bench.plan(rt.select(["arch"]), "both", "both", "match")
        forward = [(task["mode"], side) for task, _, _, side in bench.schedule(tasks, 0)]
        reverse = [(task["mode"], side) for task, _, _, side in bench.schedule(tasks, 1)]
        self.assertEqual(len(forward), 20)
        self.assertEqual(forward[:4], reverse[:4][::-1])
        self.assertEqual(forward[:4], forward[4:8][::-1])
        self.assertEqual(forward[:4], forward[-4:])

    def test_archive_grammar(self):
        for graph in ("wc", "bzip", "luindex", "arch"):
            cases = rt.select([graph])
            original, optimized = bench.plan(cases, "both", "both", "both")
            historical = bench.plan(cases, "both", "rewritten", "match", "cfg")[0]
            self.assertTrue(optimized["grammar"].endswith("_muravev2024.cnf"))
            self.assertNotEqual(optimized["grammar_sha256"], historical["grammar_sha256"])
            self.assertEqual(original["pairs_sha256"], optimized["pairs_sha256"])
            self.assertEqual(original["graph_sha256"], optimized["graph_sha256"])

    def test_unknown_graph(self):
        with self.assertRaises(ValueError):
            rt.select(["missing-graph"])


class TestOutput(unittest.TestCase):
    line = "Result: 6 (Return code: 0) \x1b[32m[OK]\x1b[0m (0.012345678 sec)\n"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def parse(self, text, error="", code=0, timeout=False):
        (self.folder / "stdout").write_text(text)
        (self.folder / "stderr").write_text(error)
        return bench.result(dict(exit_code=code, timeout=timeout, wall_seconds=901), self.folder, 6)

    def test_solver_time_only(self):
        r = self.parse("AnalysisTime: 123\n" + self.line)
        self.assertEqual(r["solver_seconds"], 0.012345678)
        self.assertTrue(r["reference_match"])

    def test_optional_memory(self):
        sample = self.parse("PeakRSSKiB: 512\nDevicePeakBytes: 12345 Samples: 7\n" + self.line)
        self.assertEqual((sample["rss_kib"], sample["device_peak_bytes"], sample["device_samples"]),
                         (512, 12345, 7))
        self.assertIsNone(self.parse(self.line)["device_peak_bytes"])

    def test_reject_bad_outputs(self):
        for text in ("AnalysisTime: 0.02\n", self.line * 2, self.line.replace("6 (", "7 ("),
                     self.line.replace("[OK]", "[Wrong]"), self.line.replace("0.012345678", "nan"),
                     self.line.replace("code: 0", "code: 1")):
            with self.subTest(text=text):
                self.assertIsNone(self.parse(text)["solver_seconds"])
        self.assertEqual(self.parse(self.line, code=1)["status"], "error")
        self.assertEqual(self.parse(self.line, timeout=True)["status"], "timeout")
        self.assertEqual(self.parse("", "cuBool error 4 at matrix.cpp", 1)["status"], "memory_error")
        self.assertEqual(self.parse("", "CUDA out of memory", 1)["status"], "oom")

    def test_only_complete_means(self):
        task, = bench.plan(rt.select(["atom"]), "gpu", "both", "match")
        runs = [dict(backend="gpu", mode="original", repeat=i, solver_seconds=t, wall_seconds=999, status="ok")
                for i, t in enumerate([1, 1, 1, 1, 6], 1)]
        summary = bench.summarize(task, runs, {})
        self.assertEqual(float(summary["gpu_mean_s"]), 2)
        self.assertAlmostEqual(float(summary["gpu_stdev_s"]), 5**0.5)
        self.assertEqual(summary["cpu_status"], "not_requested")
        self.assertFalse(bench.summarize(task, runs, {"gpu": "coordinate_mismatch"})["gpu_mean_s"])
        with self.assertRaises(ValueError):
            bench.summarize(task, runs[:-1], {})
        runs[-1]["status"] = "timeout"
        self.assertFalse(bench.summarize(task, runs, {})["gpu_mean_s"])

    @unittest.skipUnless(sys.platform == "linux", "Linux process groups")
    def test_timeout(self):
        output = self.folder / "logs"
        rec = bench.launch([sys.executable, "-c", "import time; time.sleep(20)"], self.folder,
                           os.environ.copy(), output, 0.1)
        self.assertTrue(rec["timeout"])
        self.assertNotEqual(rec["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()

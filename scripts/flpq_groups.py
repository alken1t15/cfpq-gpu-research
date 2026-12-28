"""Five-factor GPU experiment using the ordinary CFG_bench timing and export paths."""
import csv
import json
import random
import statistics
from copy import copy
from pathlib import Path
from tempfile import TemporaryDirectory

import flpq_bench as bench
from flpq_runtime import sha

GROUPS = [
    ["empty", "support", "witness", "project"],
    ["prefix", "share", "factor", "middle"],
    ["batch", "compact", "block", "format"],
    ["delta", "reuse", "disjoint"],
    ["lazy", "borrow"],
]
FULL = (1 << len(GROUPS)) - 1
CONTROL = "Am"
SEED = 4711


def variants():
    plans = {}
    for mask in range(FULL + 1):
        ids = [i for i in range(len(GROUPS)) if mask & (1 << i)]
        plans[mask] = dict(groups="+".join(str(i + 1) for i in ids) or "none",
                           options=",".join(flag for i in ids for flag in GROUPS[i]) or "none")
    plans[CONTROL] = dict(groups="control", options="all,middle")
    return plans


def describe(tasks, verbose):
    plans = variants()
    if verbose:
        for i, flags in enumerate(GROUPS, 1):
            print(f"G{i}: {','.join(flags)}")
        for key, plan in plans.items():
            print(key, plan["groups"], plan["options"])
        for task in tasks:
            print(task["graph"], task["mode"], task["grammar"])
    count = len(tasks) * len(plans)
    print(f"{len(tasks)} tasks x {len(plans)} configurations x {bench.REPEATS} rounds = "
          f"{count * bench.REPEATS} GPU timings, up to {count} separate exact checks", flush=True)


def schedule(tasks, graph):
    # Shuffle each pair of rounds, then reverse both variant and grammar order.
    rng = random.Random(f"{SEED}:{graph}")
    keys = list(variants())
    for repeat in range(1, bench.REPEATS + 1):
        if repeat % 2:
            rng.shuffle(keys)
        position = 0
        for key in keys if repeat % 2 else reversed(keys):
            for task in tasks if repeat % 2 else reversed(tasks):
                position += 1
                yield task, repeat, position, key


def settings(args, key, plan):
    selected = copy(args)
    selected.gpu_options = plan["options"]
    selected.out = args.out / "runs" / str(key)
    return selected


def manifest(args, tasks, configs):
    # Require support for all 17 flags before timing any configuration.
    meta = bench.manifest(configs[FULL], tasks, ["gpu"])
    meta.update(schema="cfg-bench-groups-v1", groups=GROUPS, seed=SEED, preflight=True,
                commands={str(k): bench.adapter_flags(v, "gpu") for k, v in configs.items()})
    meta["sources"][Path(__file__).name] = sha(Path(__file__))
    return meta


def saving(before, after):
    return 100 * (1 - after / before) if before and after is not None else None


def analyze(rows):
    # Only complete, verified cells have a mean. Am is outside the factorial design.
    cells = {(r["graph"], r["mode"], r["variant"]): r for r in rows}
    effects, grammars, best = [], [], []
    for (graph, mode, key), row in cells.items():
        def time(k):
            return cells[graph, mode, k]["mean_s"]

        row["saving_vs_none_pct"] = saving(time(0), time(key))
        row["saving_vs_Am_pct"] = saving(time(CONTROL), time(key))
        if mode == "rewritten" and (graph, "original", key) in cells:
            original = cells[graph, "original", key]
            grammars.append(dict(graph=graph, variant=key, groups=row["groups"],
                                 original_status=original["status"], rewritten_status=row["status"],
                                 original_s=original["mean_s"], rewritten_s=time(key),
                                 saving_pct=saving(original["mean_s"], time(key))))
        if key != 0:
            continue
        valid = [k for k in variants() if time(k) is not None]
        winner = min(valid, key=time) if valid else None
        best.append(dict(graph=graph, mode=mode, valid=len(valid), best_variant=winner,
                         best_s=time(winner) if valid else None, none_s=time(0), Am_s=time(CONTROL),
                         full_s=time(FULL)))
        for i, flags in enumerate(GROUPS):
            bit = 1 << i
            pairs = [(time(m), time(m | bit)) for m in range(FULL + 1) if not m & bit
                     and time(m) is not None and time(m | bit) is not None]
            effects.append(dict(graph=graph, mode=mode, group=i + 1, options=",".join(flags),
                                none_s=time(0), alone_s=time(bit), alone_saving_pct=saving(time(0), time(bit)),
                                without_s=time(FULL ^ bit), full_s=time(FULL),
                                full_saving_pct=saving(time(FULL ^ bit), time(FULL)),
                                valid_pairs=len(pairs), possible_pairs=16,
                                mean_saving_ms=1000 * statistics.mean(a - b for a, b in pairs) if pairs else None))
    return effects, grammars, best


def write_csv(path, rows, columns=None):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def save(out, rows, records):
    effects, grammars, best = analyze(rows)
    write_csv(out / "summary.csv", rows)
    write_csv(out / "effects.csv", effects)
    write_csv(out / "best.csv", best)
    write_csv(out / "grammars.csv", grammars, ["graph", "variant", "groups", "original_status",
              "rewritten_status", "original_s", "rewritten_s", "saving_pct"])
    raw = out / "results.jsonl"
    tmp = raw.with_suffix(".tmp")
    with tmp.open("w") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")
    tmp.replace(raw)


def run(args, cases, tasks):
    plans = variants()
    configs = {k: settings(args, k, v) for k, v in plans.items()}
    meta = manifest(args, tasks, configs)
    path = args.out / "manifest.json"
    if args.resume:
        bench.require(json.loads(path.read_text()) == meta, "Build, inputs, runner or parameters changed")
    else:
        args.out.mkdir(parents=True)
        bench.write_json(path, meta)
    passed = args.out / "tests/passed.json"
    if not passed.exists():
        bench.preflight(args, ["gpu"])
        bench.write_json(passed, meta["sha256"])

    rows, records = [], []
    for case in cases:
        graph = case["graph"]
        group = [t for t in tasks if t["graph"] == graph]
        samples = {(t["mode"], k): [] for t in group for k in plans}
        with TemporaryDirectory(dir=args.out) as temp:
            inputs = None
            def prepare(mode):
                nonlocal inputs
                if inputs is None:
                    inputs = bench.inputs(case, group, args.gpu_cfg, Path(temp))
                return inputs[mode]

            for task, repeat, position, key in schedule(group, graph):
                mode = task["mode"]
                selected = configs[key]
                log = selected.out / graph / mode / f"{repeat}-gpu/record.json"
                config = None if log.exists() else prepare(mode)
                if config:
                    print(f"[{len(records)+1}/{len(tasks)*len(plans)*bench.REPEATS}] variant={key}", flush=True)
                record = bench.measure(selected, task, "gpu", repeat, position, config)
                records.append(dict(record, variant=key, **plans[key]))
                samples[mode, key].append(record)
            for task in group:
                mode = task["mode"]
                for key, selected in configs.items():
                    runs = samples[mode, key]
                    check = "skipped"
                    if all(r["status"] == "ok" for r in runs):
                        log = selected.out / graph / mode / "pairs-gpu/verification.json"
                        config = None if log.exists() else prepare(mode)
                        check = bench.verify(selected, task, "gpu", config, None)
                    stats = bench.summarize(task, runs, {"gpu": check})
                    times = [r["solver_seconds"] for r in runs]
                    ok = stats["gpu_status"] == "ok" and check == "exact"
                    rows.append(dict(graph=graph, category=task["category"], mode=mode, grammar=task["grammar"],
                                     variant=key, **plans[key], expected=task["expected"], check=check,
                                     status=stats["gpu_status"], successful=stats["gpu_ok"],
                                     mean_s=statistics.mean(times) if ok else None,
                                     sd_s=statistics.stdev(times) if ok else None,
                                     **{f"s{n}": t for n, t in enumerate(times, 1)}))
        save(args.out, rows, records)
        print(f"{graph}: {len(records)} runs saved", flush=True)

    bench.require(manifest(args, tasks, configs) == meta, "Build or environment changed during series")
    files = ("manifest.json", "results.jsonl", "summary.csv", "effects.csv", "grammars.csv", "best.csv")
    bench.write_json(args.out / "completed.json", {f: sha(args.out / f) for f in files})
    failed = sum(r["mean_s"] is None for r in rows)
    print(f"{len(rows)} cells, {failed} failed. {args.out / 'summary.csv'}", flush=True)
    return not failed

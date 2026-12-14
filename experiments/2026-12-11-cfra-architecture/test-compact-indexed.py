"""Differential checks against plain set closure, including planner admission boundaries."""
import json
from pathlib import Path
import random
import runpy
import struct
from tempfile import TemporaryDirectory

C = runpy.run_path(str(Path(__file__).with_name("check-compact-indexed.py")))


def solve(edges, rules, start):
    relations = {symbol: set() for rule in rules for symbol in rule}
    for i, j, label in edges:
        relations.setdefault(label, set()).add((i, j))
    while True:
        size = sum(map(len, relations.values()))
        for target, left, *right in rules:
            if right:
                index = {}
                for u, v in relations[right[0]]:
                    index.setdefault(u, []).append(v)
                extra = {(i, j) for i, k in relations[left] for j in index.get(k, [])}
            else:
                extra = relations[left]
            relations[target].update(extra)
        if sum(map(len, relations.values())) == size:
            return sorted(relations[start])


def fixture(case):
    edges = [(63, 63, "unused"), (1, 2, "seed")]
    rules = [("D", "seed")]
    start = "D" if case == "recursive" else "Y"
    count = {"below": 15, "limit": 16, "spill": 17}.get(case, 40)
    rng = random.Random(case)
    for i in range(count):
        x, l, r = f"X{i}", f"L{i}", f"R{i}"
        if i % 2 and case not in ("below", "limit", "spill"):
            rules += [(x, "D", r), (start, l, x)]
        else:
            rules += [(x, l, "D"), (start, x, r)]
        if case in ("limit", "spill"):
            edges.append((32767, 32767, "unused"))
            edges += [(i + 3, k, l) for k in range(128)]
            edges += [(k, 35, r) for k in range(128)]
        elif case == "cross":
            # A path only exists if the planner incorrectly mixes distinct labels.
            edges += [(3, 1 if i % 2 else 4, l), (2 if i % 2 == 0 else 5, 6, r)]
        elif case == "recursive":
            edges += [(i + 3, 1 if i == 0 else i + 2, l), (2, 2, r)]
        elif case == "heavy" and i == 0:
            edges += [(20, k, l) for k in range(6)] + [(k, 33, r) for k in range(6)]
        elif case == "missing" and i % 2:
            edges += [(5, 1, l)]
        elif isinstance(case, int):
            for label in (l, r):
                edges += [(rng.randrange(6), rng.randrange(6), label) for _ in range(rng.randrange(1, 6))]
        else:
            edges += [(5, 1, l), (2, 6, r), (2, 6, r)]
    if isinstance(case, int):
        edges.extend([(2, 4, "extra"), (4, 5, "extra")])
        rules += [("D", "D", "extra"), ("Y", "extra", "D"), ("D", "Y")]
    return edges, rules, start


def main():
    report = {}
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        binary = C["diagnostic"](folder / "test", False)
        for case in ["below", "cross", "pending", "recursive", "heavy", "missing", "limit", "spill", *range(12)]:
            edges, rules, start = fixture(case)
            expected = solve(edges, rules, start)
            graph, grammar = folder / "graph", folder / "grammar"
            graph.write_text("".join(f"{i} {j} {t}\n" for i, j, t in edges))
            grammar.write_text("".join(" ".join(rule) + "\n" for rule in rules) + f"Count:\n{start}\n")
            path = folder / str(case)
            args = ["--graph", str(graph), "--grammar", str(grammar)]
            r = C["R"]["run"](binary, args, path, len(expected), export=True,
                              library_dir=C["BUILD"] / "cuBool/cubool")
            plan = C["plan"]((path / "stderr").read_text())
            actual = list(struct.iter_unpack("<II", (path / "pairs.bin").read_bytes()))
            if actual != expected:
                raise ValueError((case, sorted(set(actual) ^ set(expected))[:10]))
            if (case == "below") == bool(plan["groups"]):
                raise ValueError((case, plan))
            if case in ("limit", "spill") and plan["groups"][0]["candidates"] != 262144:
                raise ValueError((case, plan))
            if case in ("spill", "heavy") and plan["ordinary"] != 2:
                raise ValueError((case, plan))
            report[str(case)] = dict(pairs=r["pairs"], iterations=r["iterations"], plan=plan)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

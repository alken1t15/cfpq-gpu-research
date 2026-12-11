"""Verify delta-only selection and exact pairs with a small independent relational evaluator."""
import argparse
import json
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory

RUN = runpy.run_path(str(Path(__file__).with_name("run-cfra.py")))
ROOT = RUN["ROOT"]
BUILD = ROOT / "src/cfra/build-gpu-cuda124"
EDGES = "0 1 l\n0 1 l\n1 2 a\n2 3 a\n2 4 r\n3 5 r\n5 5 a\n7 7 unused\n"
RULES = "D a\nD D a\nX l D\nY X r\n"
# Different rounds contribute to the same X row. In the first case R stays fixed.
CASES = [
    ("fixed", "", "", "Y", True),
    ("epsilon", "", "D\n", "Y", True),
    ("two_consumers", "3 6 q\n", "Y X q\n", "Y", True),
    ("recursion", "4 2 l\n", "D Y\n", "Y", True),
    ("non_function", "0 2 l\n", "", "Y", False),
    ("observed", "", "", "X", False),
    ("chain", "", "Z X\n", "Z", False),
    ("right_use", "6 0 p\n", "Z p X\n", "Z", False),
    ("alternative", "6 2 b\n", "X b\n", "Y", False),
    ("second_product", "6 2 b\n", "X b D\n", "Y", False),
    ("epsilon_seed", "", "X\n", "Y", False),
    ("input_seed", "6 2 X\n", "", "Y", False),
    ("mutable_left", "6 1 b\n", "l b\n", "Y", False),
    ("mutable_right", "2 6 b\n", "r b\n", "Y", False),
    ("late_right", "2 6 b\n6 7 c\n", "P b\nT P c\nU T\nZ X U\n", "Z", False),
]


def reference(edges, rules, start):
    relations = {}
    n = 0
    for line in edges.splitlines():
        i, j, label = line.split()
        n = max(n, int(i)+1, int(j)+1)
        relations.setdefault(label, set()).add((int(i), int(j)))
    while True:
        before = sum(map(len, relations.values()))
        for rule in rules.splitlines():
            head, *rhs = rule.split()
            if not rhs:
                pairs = {(i, i) for i in range(n)}
            elif len(rhs) == 1:
                pairs = relations.get(rhs[0], set())
            else:
                pairs = {(i, k) for i, j in relations.get(rhs[0], set())
                         for t, k in relations.get(rhs[1], set()) if j == t}
            relations.setdefault(head, set()).update(pairs)
        if sum(map(len, relations.values())) == before:
            return sorted(relations.get(start, set()))


def instrument(name, code, profile):
    code = RUN["instrument"](name, code, profile)
    if name == "incremental_algo/incremental_algo.cpp":
        anchor = "    const bool reuse_delta_storage = rewritten.empty();"
        return RUN["insert_once"]("#include <cstdio>\n" + code, anchor, anchor + r'''
    std::fprintf(stderr, "DELTA_ONLY_X=%d\n", int(delta_only.contains("X")));''')
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    relink = RUN["relink"]
    relink.__globals__["instrument"] = instrument
    with TemporaryDirectory() as work:
        binary = relink(ROOT, Path(work) / "probe", diagnostic=True, build=BUILD)
        graph, grammar = Path(work) / "graph", Path(work) / "grammar"
        for name, extra_edges, extra_rules, start, eligible in CASES:
            edges, rules = EDGES + extra_edges, RULES + extra_rules
            graph.write_text(edges)
            grammar.write_text(rules + f"Count:\n{start}\n")
            expected = reference(edges, rules, start)
            folder = args.out / name
            metrics = RUN["run"](binary, ["--graph", str(graph), "--grammar", str(grammar)],
                                 folder, len(expected), export=True, library_dir=BUILD / "cuBool/cubool")
            actual = list(struct.iter_unpack("<II", (folder / "pairs.bin").read_bytes()))
            if actual != expected or f"DELTA_ONLY_X={int(eligible)}" not in (folder / "stderr").read_text().splitlines():
                raise ValueError(f"{name}: wrong path or relation {actual} vs {expected}")
            print(json.dumps(dict(case=name, delta_only=eligible, pairs=actual, iterations=metrics["iterations"])),
                  flush=True)


if __name__ == "__main__":
    main()

"""Differential checks for extraction of a common recursive right factor."""
import argparse
import json
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory

helpers = runpy.run_path(str(Path(__file__).with_name("check-functional-delta.py")))
RUN = helpers["RUN"]
edges = "0 1 l\n1 2 c\n2 3 p\n3 4 q\n4 5 seed\n6 0 y\n8 8 unused\n"
rules = "A seed\nA l C\nA l X\nX C A\nC c\nA p D\nA p Y\nY D A\nD q\n"
cases = [
    ("two_terms", "", "", "A", True),
    ("cycle", "4 0 seed\n", "", "A", True),
    ("source_observer", "", "T y A\n", "T", True),
    ("nullable", "", "A\nC\n", "A", True),
    ("variable_left", "7 1 extra\n", "l extra\n", "A", True),
    ("other_consumer", "", "T l X\n", "T", False),
    ("other_left_use", "", "T X seed\n", "T", False),
    ("chain_consumer", "", "T X\n", "T", False),
    ("start", "", "", "X", False),
    ("graph_seed", "1 5 X\n", "", "A", False),
    ("epsilon_seed", "", "X\n", "A", False),
    ("terminal_seed", "", "X c\n", "A", False),
    ("chain_seed", "", "X C\n", "A", False),
    ("second_rule", "", "X C D\n", "A", False),
]


def instrument(name, code, profile):
    code = RUN["instrument"](name, code, profile)
    if name == "incremental_algo/incremental_algo.cpp":
        anchor = "    const bool reuse_delta_storage = rewritten.empty();"
        return RUN["insert_once"]("#include <cstdio>\n" + code, anchor, anchor + r'''
    std::fprintf(stderr, "FACTORED=%d\n", int(!factored.empty()));''')
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    relink = RUN["relink"]
    relink.__globals__["instrument"] = instrument
    with TemporaryDirectory() as work:
        binary = relink(helpers["ROOT"], Path(work) / "probe", diagnostic=True, build=helpers["BUILD"])
        graph, grammar = Path(work) / "graph", Path(work) / "grammar"
        for name, add_edges, add_rules, start, eligible in cases:
            graph.write_text(edges + add_edges)
            grammar.write_text(rules + add_rules + f"Count:\n{start}\n")
            expected = helpers["reference"](edges + add_edges, rules + add_rules, start)
            folder = args.out / name
            metrics = RUN["run"](binary, ["--graph", str(graph), "--grammar", str(grammar)],
                                 folder, len(expected), export=True, library_dir=helpers["BUILD"] / "cuBool/cubool")
            actual = list(struct.iter_unpack("<II", (folder / "pairs.bin").read_bytes()))
            if actual != expected or f"FACTORED={int(eligible)}" not in (folder / "stderr").read_text().splitlines():
                raise ValueError(f"{name}: wrong path or relation {actual} vs {expected}")
            print(json.dumps(dict(case=name, factored=eligible, pairs=actual, iterations=metrics["iterations"])), flush=True)


if __name__ == "__main__":
    main()

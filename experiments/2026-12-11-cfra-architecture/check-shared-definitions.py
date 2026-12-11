"""Exact controls for shared binary definitions and exclusion of seeded relations."""
import argparse
import json
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory

helpers = runpy.run_path(str(Path(__file__).with_name("check-functional-delta.py")))
RUN = helpers["RUN"]
edges = "0 1 a\n1 2 b\n2 3 r\n3 4 a\n4 5 b\n5 6 r\n7 0 l\n0 1 a\n9 9 u\n"
rules = "B a\nC b\nX B C\nY B C\nS X r\nS l Y\n"
cases = [
    ("two_uses", "", "", "S", True),
    ("three_symbols", "", "Z B C\nS Z Y\n", "S", True),
    ("recursive_input", "3 2 b\n", "B S\n", "S", True),
    ("nullable_input", "", "C\n", "S", True),
    ("seeded_input", "4 2 Y\n", "", "S", False),
    ("epsilon", "", "Y\n", "S", False),
    ("terminal", "", "Y r\n", "S", False),
    ("chain_seed", "", "Y B\n", "S", False),
    ("chain_use", "", "T Y\n", "T", False),
    ("start", "", "", "Y", False),
    ("other_definition", "", "Y C B\n", "S", False),
]


def instrument(name, code, profile):
    code = RUN["instrument"](name, code, profile)
    if name == "incremental_algo/incremental_algo.cpp":
        anchor = "    const bool reuse_delta_storage = rewritten.empty();"
        return RUN["insert_once"]("#include <cstdio>\n" + code, anchor, anchor + r'''
    std::fprintf(stderr, "SHARED=%d\n", int(!shared.empty()));''')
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
            if actual != expected or f"SHARED={int(eligible)}" not in (folder / "stderr").read_text().splitlines():
                raise ValueError(f"{name}: wrong path or relation {actual} vs {expected}")
            print(json.dumps(dict(case=name, shared=eligible, pairs=actual, iterations=metrics["iterations"])), flush=True)


if __name__ == "__main__":
    main()

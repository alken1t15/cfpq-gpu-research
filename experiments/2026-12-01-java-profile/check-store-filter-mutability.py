"""Verify that CFRA preserves new pairs on input labels produced by grammar rules."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

binary = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as work:
    graph = Path(work) / "graph.txt"
    grammar = Path(work) / "grammar.cnf"
    cases = (
        ("left", "0 2 store_i_0\n1 3 write\n3 5 a\n5 4 b\n",
         "PTh X Y\nX a\nY b\nst_PTh_i_0 store_i_0 PTh\n", "st_PTh_i_0", "store_i_0"),
        ("right", "1 4 store_i_0\n2 5 write\n0 2 flow\n",
         "Al flow\nAl_store_i_0 Al store_i_0\n", "Al_store_i_0", "store_i_0"),
        ("right-load", "1 4 load_r_i_0\n2 5 write\n0 2 flow\n",
         "Al flow\nAl_load_r_i_0 Al load_r_i_0\n", "Al_load_r_i_0", "load_r_i_0"),
        ("left-load", "0 2 load_r_i_0\n1 3 write\n3 5 a\n5 4 b\n",
         "FTh X Y\nX a\nY b\nld_r_FTh_i_0 load_r_i_0 FTh\n",
         "ld_r_FTh_i_0", "load_r_i_0"),
    )
    for operand, edges, rules, start, label in cases:
        graph.write_text(edges)
        for extra_rule, expected in (("", 0), (f"{label} write\n", 1)):
            grammar.write_text(rules + extra_rule + f"Count:\n{start}\n")
            result = subprocess.run(
                [binary, "--graph", graph, "--grammar", grammar, "--algo", "incremental"],
                check=True, capture_output=True, text=True, timeout=30)
            match = re.search(r"^#SEdges: (\d+)$", result.stdout, re.MULTILINE)
            if not match or int(match[1]) != expected:
                raise RuntimeError(f"{operand}: expected {expected} pairs: {result.stdout}\n{result.stderr}")
            print(f"{operand}: expected {expected} pairs, got {match[1]}")

"""Verify that CFRA preserves new pairs on a store symbol produced by a rule."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

binary = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as work:
    graph = Path(work) / "graph.txt"
    grammar = Path(work) / "grammar.cnf"
    graph.write_text("0 2 store_i_0\n1 3 write\n3 5 a\n5 4 b\n")
    rules = "PTh X Y\nX a\nY b\nst_PTh_i_0 store_i_0 PTh\n"
    for extra_rule, expected in (("", 0), ("store_i_0 write\n", 1)):
        grammar.write_text(rules + extra_rule + "Count:\nst_PTh_i_0\n")
        result = subprocess.run(
            [binary, "--graph", graph, "--grammar", grammar, "--algo", "incremental"],
            check=True, capture_output=True, text=True, timeout=30)
        match = re.search(r"^#SEdges: (\d+)$", result.stdout, re.MULTILINE)
        if not match or int(match[1]) != expected:
            raise RuntimeError(f"Expected {expected} pairs: {result.stdout}\n{result.stderr}")
        print(f"Expected {expected} pairs, got {match[1]}")

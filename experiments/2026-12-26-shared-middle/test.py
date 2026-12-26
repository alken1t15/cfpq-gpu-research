"""Compare both recursion directions against a scalar least-fixed-point oracle."""
import argparse
from collections import defaultdict
import os
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory


def product(a, b):
    return {(i, j) for i, t in a for u, j in b if t == u}


def example(name):
    k = 15 if name == "small" else 18
    graph = ["63 63 unused", "1 2 seed", "2 3 back", "4 5 seed", "5 6 back"]
    rules = ["P seed", "Q back", "P X_i P", "X_i A_i B_i", "A_i l_i P", "B_i Q r_i",
             "Q Q Y_i", "Y_i C_i D_i", "C_i s_i P", "D_i Q t_i", "Answer P", "Answer Q"]
    if name == "epsilon":
        rules.append("Q")
    if name == "multiple":
        rules.extend(["X_i extra", "Y_i extra"])
        graph.append("32 1 extra")
    if name == "visible":
        rules.extend(["Answer X_i", "Answer Y_i"])
    if name == "shared":
        rules.extend(["Answer A_i", "Answer D_i"])
    if name == "collision":
        graph.extend(["38 1 X_i 0", "39 1 B_i 1"])
    for i in range(k):
        # The same inner pairs recur across indices. A cross-index product
        # would add spurious pairs to the start relation.
        graph.extend([f"{10+i} 1 l_i {i}", f"3 {4 if i%2 else 1} r_i {i}",
                      f"{3 if i%2 else 6} 4 s_i {i}", f"6 {40+i} t_i {i}"])
    graph.extend(["10 1 l_i 0", "30 1 l_i 100", "3 4 r_i 101"])
    if name == "mixed":
        graph.extend(f"{i} 1 l_i 0" for i in range(40))
    return graph, rules


def oracle(graph, rules):
    m = defaultdict(set)
    ids = set()
    for line in graph:
        a, b, label, *idx = line.split()
        if idx:
            ids.add(idx[0])
            label += "_" + idx[0]
        m[label].add((int(a), int(b)))
    expanded = []
    for line in rules:
        parts = line.split()
        for index in ids if "_i" in line else [""]:
            expanded.append([s+"_"+index if s.endswith("_i") else s for s in parts])
    while True:
        before = sum(map(len, m.values()))
        for a, *rhs in expanded:
            if len(rhs) == 2:
                m[a].update(product(m[rhs[0]], m[rhs[1]]))
            elif rhs:
                m[a].update(m[rhs[0]])
            else:
                m[a].update((i, i) for i in range(64))
        if before == sum(map(len, m.values())):
            return sorted(m["Answer"])


def main(build, path):
    g, cnf, output = path/"graph.g", path/"rules.cnf", path/"answer.bin"
    env = dict(os.environ, CFRA_PAIRS=str(output), CFRA_OPTION_STATS="1",
               LD_LIBRARY_PATH=str(build/"cuBool/cubool"))
    for name in ("positive", "epsilon", "shared", "visible", "multiple", "small", "mixed", "collision"):
        graph, rules = example(name)
        expected = oracle(graph, rules)
        g.write_text("\n".join(graph) + "\n")
        cnf.write_text("\n".join(rules) + "\nCount:\nAnswer\n")
        for flags in ("all", "middle", "all,middle", "all,middle,block,format,lazy,borrow"):
            output.unlink(missing_ok=True)
            result = subprocess.run([build/"cfra-pairs", "--algo", "incremental", "--solver-time",
                                     "--cfg-bench-input", "--graph", g, "--grammar", cnf, "--gpu-options", flags],
                                    env=env, text=True, capture_output=True, timeout=60)
            if result.returncode or list(struct.iter_unpack("<II", output.read_bytes())) != expected:
                raise RuntimeError((name, flags, result.stderr, result.stdout))
            folded = re.findall(r"^SharedMiddle: (\d+) ", result.stderr, re.M)
            active = name in ("positive", "epsilon", "mixed", "collision")
            if "middle" in flags and (len(folded) != 1 or bool(int(folded[0])) != active):
                raise ValueError((name, flags, folded))
            print(name, flags, len(expected), folded, "exact", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        main(args.gpu_build.resolve(), Path(temp))

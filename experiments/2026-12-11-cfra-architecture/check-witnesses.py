"""Independent tests for the CUDA witness probe and for pruning private grammar intermediates."""
import ctypes as C
import json
import os
from pathlib import Path
import random
import runpy
import struct
import subprocess
import sys
import tempfile

RUN = runpy.run_path(str(Path(__file__).with_name("run-cfra.py")))


def probes(lib):
    matrix, idx = C.c_void_p, C.c_uint32
    ip = C.POINTER(idx)
    for name, args in {
        "Initialize": [idx], "Finalize": [], "Matrix_New": [C.POINTER(matrix), idx, idx],
        "Matrix_Free": [matrix], "Matrix_SetElement": [matrix, idx, idx],
        "Matrix_ProbeRectangles": [matrix, matrix, matrix, ip, idx],
    }.items():
        getattr(lib, "cuBool_" + name).argtypes = args

    def call(name, *args, status=0):
        result = getattr(lib, "cuBool_" + name)(*args)
        if result != status:
            raise RuntimeError((name, result, status))

    allocated = []

    def make(n, m, entries):
        handle = matrix()
        call("Matrix_New", C.byref(handle), n, m)
        allocated.append(handle)
        for i, j in entries:
            call("Matrix_SetElement", handle, i, j)
        return handle

    call("Initialize", 0)
    try:
        rng = random.Random(22664)
        total = 0
        for n, m, size in [(1, 1, 1), (17, 33, 16), (289, 127, 129), (130, 513, 255)]:
            # Empty selectors, duplicate inserts and a rectangle larger than one block.
            left = [set(rng.sample(range(n), rng.randrange(min(n, 12) + 1))) for _ in range(size)]
            right = [set(rng.sample(range(m), rng.randrange(min(m, 25) + 1))) for _ in range(size)]
            left[0], right[0] = set(range(n)), set(range(m))
            a = make(size, n, [(i, u) for i in range(size) for u in left[i]])
            b = make(size, m, [(i, v) for i in range(size) for v in right[i]])
            d = make(n, m, [])
            pairs = set()
            flags = (idx * size)()
            call("Matrix_ProbeRectangles", d, a, b, flags, size + 1, status=5)
            call("Matrix_ProbeRectangles", d, a, b, None, size, status=5)
            for count in (0, 1, 41, 211):
                for _ in range(count):
                    u, v = rng.randrange(n), rng.randrange(m)
                    pairs.add((u, v))
                    call("Matrix_SetElement", d, u, v)
                call("Matrix_ProbeRectangles", d, a, b, flags, size)
                expected = [int(any(u in l and v in r for u, v in pairs)) for l, r in zip(left, right)]
                if list(flags) != expected:
                    raise ValueError((n, m, count, "witness flags"))
                total += size
        return total
    finally:
        for handle in reversed(allocated):
            call("Matrix_Free", handle)
        call("Finalize")


def fixture(kind):
    n = 48
    edges = [(47, 47, "unused"), (1, 2, "c"), (2, 3, "b"), (3, 4, "b"),
             (0, 1, "a"), (1, 2, "c"), (30, 30, "t")]
    rules = [("D", "c"), ("D", "a", "D"), ("D", "D", "b")]
    start = "Y"
    for i in range(40):
        l, r, x = f"L{i}", f"R{i}", f"X{i}"
        edges.extend([(i + 5, i % 2, l), ((i % 5) + 2, 44 - i, r)])
        if i % 2:
            rules += [(x, "D", r), ("Y", l, x)]
        else:
            rules += [(x, l, "D"), ("Y", x, r)]
    if kind == "epsilon":
        rules += [("D",), ("X0",), ("X1",)]
    if kind == "chain":
        rules += [("Y", "X4"), ("X9", "D"), ("X6", "t")]
    if kind == "second_use":
        rules += [("Y", "X4", "b"), ("Y", "a", "X9"), ("X6", "a", "c")]
    if kind == "mutable":
        rules += [("R4", "c"), ("L9", "a")]
    if kind == "start":
        start = "X4"
    if kind == "seed":
        edges.extend([(36, 36, "X0"), (36, 45, "R0")])
    if kind == "empty":
        edges = [(i, 42 if t.startswith("L") else j, t) for i, j, t in edges]
    relations = {symbol: set() for rule in rules for symbol in rule}
    for i, j, t in edges:
        relations.setdefault(t, set()).add((i, j))
    while True:
        before = sum(map(len, relations.values()))
        for x, *rhs in rules:
            if len(rhs) == 2:
                p, q = (relations[s] for s in rhs)
                add = {(i, j) for i, k in p for h, j in q if h == k}
            elif rhs:
                add = relations[rhs[0]]
            else:
                add = {(i, i) for i in range(n)}
            relations[x].update(add)
        if before == sum(map(len, relations.values())):
            break
    return (''.join(f"{i} {j} {t}\n" for i, j, t in edges),
            ''.join(' '.join(t) + '\n' for t in rules) + f'Count:\n{start}\n', sorted(relations[start]))


def main():
    build = Path(sys.argv[1]).resolve()
    libs = build / "cuBool/cubool"
    report = {"flags": probes(C.CDLL(str(libs / "libcubool.so"))), "cases": {}}
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        exe = RUN["relink"](RUN["ROOT"], folder / "test", build=build, diagnostic=True)
        for case in ("both", "epsilon", "chain", "second_use", "mutable", "start", "seed", "empty"):
            graph, grammar, expected = fixture(case)
            (folder / "graph").write_text(graph)
            (folder / "grammar").write_text(grammar)
            path = folder / (case + ".bin")
            env = dict(os.environ, LD_LIBRARY_PATH=str(libs), CFRA_PAIRS=str(path))
            cmd = [str(exe), "--algo", "incremental", "--grammar", str(folder / "grammar"),
                   "--graph", str(folder / "graph")]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, timeout=60, env=env)
            actual = list(struct.iter_unpack("<II", path.read_bytes()))
            if actual != expected:
                raise ValueError((case, sorted(set(actual) ^ set(expected))[:10]))
            report["cases"][case] = len(actual)
    print(json.dumps(report))


if __name__ == "__main__":
    main()

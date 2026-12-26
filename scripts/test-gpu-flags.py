"""Exercise format selection, lazy difference and block-index separation against a scalar oracle."""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-build", type=Path, required=True)
    parser.add_argument("--borrow", action="store_true", help="Also test read-only first-round inputs")
    args = parser.parse_args()
    build = args.gpu_build.resolve()
    with TemporaryDirectory() as work:
        root = Path(work)
        grammar, graph, output = root / "test.cnf", root / "test.g", root / "pairs.bin"
        grammar.write_text("S\nS S S\nS F\nF x y\nS a_i b_i\nCount:\nS\n")
        # All 17 products share an inner vertex. Mixing block IDs produces
        # spurious off-diagonal edges. The 17th block also tests the singleton.
        edges = [f"{i} 90 x" for i in range(80)] + ["90 91 y", "90 91 y", "110 110 unused"]
        expected = {(i, i) for i in range(111)} | {(i, 91) for i in range(80)}
        for i in range(17):
            edges.extend([f"{i} 89 a_i {i}", f"89 {i+1} b_i {i}"])
            expected.add((i, i+1))
        graph.write_text("\n".join(edges) + "\n")
        while True:
            new = {(a, d) for a, b in expected for c, d in expected if b == c} - expected
            if not new:
                break
            expected.update(new)
        env = dict(os.environ, CFRA_PAIRS=str(output), CFRA_OPTION_STATS="1",
                   LD_LIBRARY_PATH=str(build / "cuBool/cubool"))
        names = ["empty", "format", "lazy", "block"]
        if args.borrow:
            names.append("borrow")
        for mask in range(1 << len(names)):
            flags = ",".join(name for i, name in enumerate(names) if mask & (1 << i)) or "none"
            output.unlink(missing_ok=True)
            run = subprocess.run([build / "cfra-pairs", "--algo", "incremental", "--solver-time",
                                  "--cfg-bench-input", "--grammar", grammar, "--graph", graph,
                                  "--gpu-options", flags], env=env, text=True, capture_output=True, timeout=60)
            if run.returncode:
                raise RuntimeError(f"{flags}: {run.stderr}")
            pairs = list(struct.iter_unpack("<II", output.read_bytes()))
            if sorted(expected) != pairs:
                raise ValueError(f"{flags}: missing={expected-set(pairs)}, extra={set(pairs)-expected}")
            counters = re.search(r"^OptionStats: (\d+) (\d+) (\d+) (\d+)$", run.stderr, re.M)
            if not counters or any(bool(int(counters[i])) != bool(mask & (1 << i)) for i in (1, 2, 3)):
                raise ValueError(f"Unexpected activation for {flags}: {run.stderr}")
            transfers = re.search(r"^DeltaTransfers: (\d+)$", run.stderr, re.M)
            if transfers and bool(int(transfers[1])) != bool(mask & 4):
                raise ValueError(f"Unexpected delta transfer for {flags}: {run.stderr}")
            if mask & 16 and not re.search(r"^BorrowedLabels: 36$", run.stderr, re.M):
                raise ValueError(f"Unexpected immutable label count for {flags}: {run.stderr}")
            print(flags, len(pairs), counters[0], flush=True)

        if args.borrow:
            # The same label can occur on both sides. If a rule also writes it,
            # its stored value and its delta must remain independently owned.
            for rules, edges, labels, expected in [
                ("S a a", "0 1 a\n1 2 a\n2 2 a", 1, [(0, 2), (1, 2), (2, 2)]),
                ("S a a\na c d", "0 1 a\n1 2 a\n3 4 a\n2 5 c\n5 3 d", 2, [(0, 2), (1, 3), (2, 4)]),
            ]:
                grammar.write_text(rules + "\nCount:\nS\n")
                graph.write_text(edges + "\n")
                for flags in ("all", "borrow", "all,borrow", "all,block,lazy,format,borrow"):
                    output.unlink(missing_ok=True)
                    run = subprocess.run([build / "cfra-pairs", "--algo", "incremental", "--solver-time",
                                          "--cfg-bench-input", "--grammar", grammar, "--graph", graph,
                                          "--gpu-options", flags], env=env, text=True, capture_output=True, timeout=60)
                    if run.returncode or list(struct.iter_unpack("<II", output.read_bytes())) != expected:
                        raise ValueError(f"Repeated operand failed for {rules} / {flags}: {run.stderr}")
                    if "borrow" in flags and f"BorrowedLabels: {labels}" not in run.stderr.splitlines():
                        raise ValueError(run.stderr)
                    print("repeated operand", labels, flags, "exact", flush=True)


if __name__ == "__main__":
    main()

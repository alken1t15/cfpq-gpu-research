"""Combine preserved, removed and partially filtered rows in a single launch."""
from pathlib import Path
import runpy
import sys


def cases():
    for width in (1, 3, 4, 5, 31, 32, 33, 127, 128, 129, 4097):
        for sparse in (True, False):
            for shift in range(5):
                rows = (width * 9 + 1) if sparse else 13
                a, b = set(), set()
                for r in range(10):
                    row = (rows - 1 - r) if r < 5 else (r - 5)
                    role = (r + shift) % 5
                    for j in range(width):
                        if role != 4:
                            a.add((row, 2*j))
                        if role == 0:
                            b.add((row, 2*j+1))  # Keep the entire row despite non-empty B.
                        elif role in (1, 4) or (role == 2 and j % 3 == 0):
                            b.add((row, 2*j))
                        # role 3 leaves B empty
                yield f"{width}-{int(sparse)}-{shift}", rows, 2*width, a, b


if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("check-diff-width.py")))["check"](sys.argv[1], cases())

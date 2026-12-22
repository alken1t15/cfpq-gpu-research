"""Reallocate CSR row arrays at the old and new cache limits with changing contents."""
import argparse
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent


def cases(limit):
    for mb in sorted({1, limit}):
        for delta in (-1, 0, 1):
            # A CSR row array contains rows + 1 uint32 offsets.
            rows = (mb << 18) - 1 + delta
            for turn in range(4):
                first = 0 if turn % 2 == 0 else rows // 2
                a = {(first, j) for j in range(turn, 65, 2)} | {(rows-1, turn)}
                b = {(first, j) for j in range(0, 65, 3)} | {(1, turn)}
                yield f"{mb}MiB-{delta}-{turn}", rows, 65, a, b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("limit", type=int)
    args = parser.parse_args()
    suite = runpy.run_path(str(HERE / "check-diff-width.py"))
    suite["check"](args.library, cases(args.limit))


if __name__ == "__main__":
    main()

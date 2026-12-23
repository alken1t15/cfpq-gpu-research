"""Alternate matrix contents in and around adjacent allocator buckets."""
import argparse
from pathlib import Path
import runpy


def cases(step, limit=16, large_step=None):
    boundaries = [step, 2 * step, 16 << 20]
    if limit != 16:
        boundaries.append(limit << 20)
        if large_step and large_step != step:
            boundaries.append((16 << 20) + large_step)
    for boundary in boundaries:
        for turn, delta in enumerate((-2, 0, -1, 1, 2, 0, -2, 1)):
            rows = boundary // 4 - 1 + delta
            a = {(0, turn), (rows - 1, 32)} | {(rows // 2, j) for j in range(turn, 129, 2)}
            b = {(1, turn), (rows - 1, 32)} | {(rows // 2, j) for j in range(0, 129, 3)}
            yield f"{boundary}-{turn}", rows, 129, a, b
    for turn, delta in enumerate((0, -2, -1, 1, -3, 0, 2, -1)):
        n = step // 4 + delta
        a = {(0, j) for j in range(n)} | {(1, 0)}
        b = {(1, 0), (0, n)}
        yield f"columns-{turn}", 3, n+1, a, b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("step", type=int)
    parser.add_argument("--limit", type=int, default=16)
    parser.add_argument("--large-step", type=int)
    args = parser.parse_args()
    suite = runpy.run_path(str(Path(__file__).with_name("check-diff-width.py")))
    suite["check"](args.library, cases(args.step, args.limit, args.large_step))


if __name__ == "__main__":
    main()

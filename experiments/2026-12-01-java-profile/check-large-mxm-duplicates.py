"""Check overlapping output columns on both sides of the global-row threshold."""
from pathlib import Path
import runpy


def cases():
    left = {(0, 0), (0, 1)}
    for columns, overlap in ((5000, 2048), (5000, 2049), (4098, 2049)):
        right = {(row, column) for row in range(2) for column in range(overlap)}
        yield f"overlap-{overlap}-width-{columns}", (1, 2, columns), left, right
    right = {(0, column) for column in range(3000)}
    right.update((1, column) for column in range(2000, 5000))
    right.add((2, 7999))
    left = {(0, 0), (0, 1), (1, 2), (2, 0)}
    yield "mixed-global-block-and-subwarp", (3, 3, 8000), left, right


suite = runpy.run_path(str(Path(__file__).resolve().parents[2] /
                           "scripts/check-gpu-mxm-boundaries.py"))
main = suite["main"]
main.__globals__["cases"] = cases
raise SystemExit(main())

"""Verify a CFRA pair export against the FLPQ_Data 6.0.0 answer matrix."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import tarfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("member", help="Path to results.mtx inside the graph archive")
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    with tarfile.open(args.archive) as archive:
        source = archive.extractfile(args.member).read()
    lines = iter(source.splitlines())
    if next(lines).strip().lower() != b"%%matrixmarket matrix coordinate pattern general":
        raise ValueError("Expected a general MatrixMarket pattern matrix")
    items = (line.split() for line in lines if line.strip() and not line.startswith(b"%"))
    rows, cols, size = map(int, next(items))
    # FLPQ_Data coordinates used by the CFRA importer are already zero-based.
    expected = {(int(row), int(col)) for row, col in items}
    if len(expected) != size or any(not (0 <= row < rows and 0 <= col < cols) for row, col in expected):
        raise ValueError("Invalid catalog matrix size or coordinates")
    summary = {"answer_sha256": hashlib.sha256(source).hexdigest(), "pairs": size, "exports": []}
    for path in args.exports:
        data = path.read_bytes()
        if len(data) != size * 8 or set(struct.iter_unpack("<II", data)) != expected:
            raise ValueError(f"Different relation in {path}")
        summary["exports"].append({"path": str(path), "sha256": hashlib.sha256(data).hexdigest()})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

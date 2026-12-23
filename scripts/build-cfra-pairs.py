#!/usr/bin/env python3
"""Build an untimed pair exporter next to the unmodified solver (CMake Makefiles)."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 scripts/build-cfra-pairs.py <CFRA build directory>")
    build = Path(sys.argv[1]).resolve()
    helpers = runpy.run_path(str(ROOT / "experiments/2026-12-11-cfra-architecture/run-cfra.py"))
    with TemporaryDirectory(dir=build) as temp:
        binary = helpers["relink"](ROOT, Path(temp) / "export", diagnostic=True, build=build)
        binary.replace(build / "cfra-pairs")
    print(build / "cfra-pairs")


if __name__ == "__main__":
    main()

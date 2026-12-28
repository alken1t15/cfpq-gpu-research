"""Rebuild one overview from the two separately measured smoke-test graphs."""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import flpq_group_report as report
from flpq_report import prepare_pdf


def main():
    meta, graphs, effects, savings = report.load(HERE / "wc")
    other, tables, changes, grammar = report.load(HERE / "atom")
    for field in meta.keys() - {"tasks", "sources"}:
        if meta[field] != other[field]:
            raise ValueError(f"Inconsistent series: {field}")
    for name in meta["sources"].keys() - {"run-flpq.py"}:
        if meta["sources"][name] != other["sources"][name]:
            raise ValueError(f"Different code: {name}")
    if graphs.keys() & tables.keys():
        raise ValueError("Overlapping graphs")
    meta["tasks"].extend(other["tasks"])
    args = runpy.run_path(str(ROOT / "scripts/run-flpq.py"))
    prepare_pdf()
    output = ROOT / "output/pdf/cfpq-gpu-groups"
    output.mkdir(parents=True, exist_ok=True)
    report.write_report(output, args["GPU_SHORT"], args["GPU_BASE"], meta, graphs | tables,
                        effects | changes, savings | grammar)


if __name__ == "__main__":
    main()

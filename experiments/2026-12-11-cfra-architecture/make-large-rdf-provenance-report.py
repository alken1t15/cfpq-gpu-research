"""Append large RDF and provenance benchmarks to the existing FLPQ PDF."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
REPORT = runpy.run_path(str(HERE / "make-more-pairs-report.py"))
STAGES = ("provenance", "geospecies", "hierarchy", "enzyme", "taxonomy")
SIDES = ("cpu", "gpu")
OUT = REPORT["OUT"].with_name("cfpq-flpq-table-large-rdf-provenance.pdf")


def new_rows():
    stock = REPORT["manifest"]("compact-indexed-smallcpu")
    for stage in STAGES:
        tag = "large-rdf-provenance-" + stage
        manifest = REPORT["manifest"](tag)
        if any(manifest[key] != stock[key] for key in ("cpu", "gpu", "libraries", "cpu_source", "modes")):
            raise ValueError(f"{stage}: build mismatch")
        if (manifest["timeout"], manifest["cpu_as_mib"]) != (300, 6400):
            raise ValueError(f"{stage}: resource limits")
        runs = REPORT["load"](tag)
        if {row["graph"] for row in runs} != set(manifest["graphs"]):
            raise ValueError(f"{stage}: graph list mismatch")
        for i, graph in enumerate(manifest["graphs"]):
            group = [row for row in runs if row["graph"] == graph]
            initial = group[0]
            if len(group) != 3:
                raise ValueError(f"{graph}: missing warmup or paired measurements")
            for n, row in enumerate(group):
                order = SIDES[::-1] if (i + n) % 2 else SIDES
                if row["pair"] != n or tuple(row["order"]) != order or not row["comparable"]:
                    raise ValueError(f"{graph}: failed pair or unexpected order")
                if row["phase"] != ("measure" if n else "warmup"):
                    raise ValueError(f"{graph}: unexpected phase")
                for key in ("expected", "cfra_graph", "cfg_bench_graph", "grammar_sha256"):
                    if row[key] != initial[key]:
                        raise ValueError(f"{graph}: input changed")
                for side in SIDES:
                    record = row["variants"][side]
                    if (not record["completed"] or not record["reference_match"] or record["exit_code"] != 0
                            or record["pairs"] != initial["expected"]):
                        raise ValueError(f"{graph}: invalid {side} result")
            label = REPORT["CATEGORY"][initial["category"]]
            ref = REPORT["integer"](initial["expected"])
            yield label, graph, ref, *(REPORT["fmt"](REPORT["wall"](group[1:], side)) for side in SIDES)


def main():
    categories = list(REPORT["REPORT"]["CATEGORY"])
    rows = REPORT["table_rows"]() + list(new_rows())
    if len({row[1] for row in rows}) != len(rows):
        raise ValueError("Duplicate graph")
    rows.sort(key=lambda row: categories.index(row[0]))
    draw = REPORT["draw"]
    draw.__globals__["OUT"] = OUT
    draw(rows, note="Для taxonomy число пар взято из CSV. Эталонная матрица в архиве пуста.")
    print(OUT)


if __name__ == "__main__":
    main()

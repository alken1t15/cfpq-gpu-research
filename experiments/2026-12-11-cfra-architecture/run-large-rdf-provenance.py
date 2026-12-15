"""Select the FLPQ query and reuse the stock comparison protocol."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
RUN = runpy.run_path(str(HERE / "run-more-pairs.py"))
BROADER = {"enzyme", "geospecies"}
DEFAULT = RUN["QUERIES"]["rdf"]


def prepare(name, work):
    RUN["QUERIES"]["rdf"] = "nested_parentheses_broaderTransitive.cnf" if name in BROADER else DEFAULT
    return RUN["prepare"](name, work)


if __name__ == "__main__":
    RUN["main"].__globals__["prepare"] = prepare
    RUN["main"]()

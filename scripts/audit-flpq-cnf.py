"""Inventory CFPQ grammars in FLPQ 6 archives, including unlisted CNF variants."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

try:
    from isal import igzip as gzip
except ImportError:
    import gzip

parser = argparse.ArgumentParser()
parser.add_argument("dataset", type=Path, help="FLPQ_Data checkout/flpq_data/dataset")
parser.add_argument("output", type=Path)
parser.add_argument("--archives", type=Path, default=Path("data/flpq-all/6.0.0/graph"))
parser.add_argument("--cfg", type=Path, help="Compare the two optimized CFG_bench files by rule multiset")
args = parser.parse_args()
registry = json.loads((args.dataset / "registry.json").read_text())
if registry["version"] != "6.0.0":
    raise ValueError("This audit targets FLPQ 6.0.0")
args.archives.mkdir(parents=True, exist_ok=True)
args.output.mkdir(parents=True, exist_ok=True)
with (args.dataset / "reachable_pairs.csv").open() as f:
    answers = {(r["graph"], r["grammar"]): r["num_reachable_pairs"]
               for r in csv.DictReader(f) if r["query_class"] == "cfpq"}


# Only compare identifiers in memory. Solver inputs remain the original bytes.
RENAMES = {
    "java_points_to": {
        "LPFS_i": "ld_PT_FT_st_i", "LP_i": "ld_PT_i", "FS_i": "FT_st_i",
        "SPFL_i": "st_r_PT_FT_ld_r_i", "SP_i": "st_r_PT_i", "FL_i": "FT_ld_r_i",
    },
    "c_alias": {"M": "S", "N2": "N1_S", "N3": "N2", "AM": "A_S"},
}


def rules(data, rename=None):
    rename = rename or {}
    body, footer = data.decode().split("Count:")
    start, = footer.split()
    rows = [line.split() for line in body.splitlines() if line.strip()]
    if any(len(row) > 3 for row in rows) or start not in {row[0] for row in rows}:
        raise ValueError(f"Invalid grammar for {start}")
    return rename.get(start, start), Counter(tuple(rename.get(x, x) for x in row) for row in rows)


def audit(name):
    graph = registry["graphs"][name]
    queries = {q["name"] for q in graph["queries"] if q["class"] == "cfpq"}
    if not queries:
        return [[name, graph["category"], "", "", "", "", "", "no_cfpq"]]
    file = args.archives / (name + ".tar.gz")
    with TemporaryDirectory(dir=args.archives) as temp:
        path = file if file.exists() else Path(temp) / file.name
        if not path.exists():
            subprocess.run(["curl", "-fsSL", "--retry", "4", "-o", path,
                            "https://cfpq-data.storage.yandexcloud.net/6.0.0/graph/" + file.name], check=True)
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024**2), b""):
                digest.update(chunk)
        if digest.hexdigest() != graph["sha256"]:
            raise ValueError(f"{name}: archive checksum")
        if file != path:
            path.replace(file)
    found = {}
    with gzip.open(file, "rb") as stream, tarfile.open(fileobj=stream, mode="r:") as archive:
        for member in archive:
            parts = Path(member.name).parts
            if not member.isfile() or not member.name.endswith(".cnf"):
                continue
            if len(parts) != 5 or parts[:3] != (name, "queries", "cfpq"):
                raise ValueError(member.name)
            key = parts[3:]
            if key in found or key[0] not in queries:
                raise ValueError(member.name)
            with archive.extractfile(member) as source:
                data = source.read()
            rules(data)
            if args.cfg and key[1] == key[0] + "_muravev2024.cnf":
                historical = args.cfg / "data/grammars" / (key[0] + "_rewritten.cnf")
                if rules(data, RENAMES[key[0]]) != rules(historical.read_bytes()):
                    raise ValueError(f"Different productions: {member.name}")
            found[key] = hashlib.sha256(data).hexdigest()
            # Several archives can contain exactly the same CNF.
            with TemporaryDirectory(dir=args.output) as scratch:
                copy = Path(scratch) / "query.cnf"
                copy.write_bytes(data)
                copy.replace(args.output / found[key])
    rows = []
    for query in sorted(queries):
        original = query + ".cnf"
        variant = query + "_muravev2024.cnf"
        expected = answers.get((name, original), "")
        status = "listed" if expected else "no_count"
        if (query, original) not in found:
            status = "missing"
        if query in ("java_points_to", "c_alias") and (query, variant) not in found:
            status = "missing_variant"
        extra = [f for q, f in found if q == query and f not in (original, variant)]
        rows.append([name, graph["category"], original, found.get((query, original), ""),
                     found.get((query, variant), ""), expected, "|".join(extra), status])
    listed = {f for g, f in answers if g == name}
    if listed != {q + ".cnf" for q in queries}:
        raise ValueError(f"Registry/CSV mismatch: {name}")
    print(name, len(rows), flush=True)
    return rows


with ThreadPoolExecutor(6) as pool:
    rows = list(pool.map(audit, sorted(registry["graphs"])))
with (args.output / "inventory.csv").open("w", newline="") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["graph", "category", "grammar", "original_sha256", "muravev2024_sha256",
                     "expected", "additional", "status"])
    for group in rows:
        writer.writerows(group)

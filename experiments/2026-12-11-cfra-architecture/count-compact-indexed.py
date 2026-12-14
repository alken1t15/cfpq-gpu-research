"""Count occupied rows and estimate static pair costs before grammar rewriting."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

RUN = runpy.run_path(str(Path(__file__).with_name("run-cfra.py")))
IMPORT = RUN["IMPORTER"]
CATEGORIES = {
    "java_points_to": ["tradebeans", "tradesoap", "jython", "jackson", "avrora", "luindex", "gson"],
    "name_resolution": ["jsonpath", "jiaozi", "shattered_pixel_dungeon", "libgdx"],
}


def count(graph, path):
    rows, cols, nnz = defaultdict(set), defaultdict(set), Counter()
    with path.open() as stream:
        for line in stream:
            i, j, label = line.split()
            rows[label].add(int(i))
            cols[label].add(int(j))
            nnz[label] += 1
    stats = []
    for a, b in [("load", "store"), ("store_r", "load_r"), ("psh", "pp"), ("vpsh", "vpp")]:
        pairs = [(l, b+l[len(a):]) for l in rows if l.startswith(a+"_i_") and b+l[len(a):] in rows]
        if pairs:
            costs = [nnz[l]*nnz[r] for l, r in pairs]
            stats.append(dict(left=a, right=b, matched=len(pairs), edges=sum(nnz[l]+nnz[r] for l, r in pairs),
                              edge_product=sum(costs), largest=max(costs),
                              middle=sum(len(cols[l])*len(rows[r]) for l, r in pairs)))
    return dict(graph=graph, sha256=IMPORT["sha256"](path), rows=sum(map(len, rows.values())),
                edges=sum(nnz.values()), groups=stats)


if __name__ == "__main__":
    for category, graphs in CATEGORIES.items():
        for graph in graphs:
            with TemporaryDirectory() as work:
                source = RUN["DATA"] / "graph" / f"{graph}.tar.gz"
                path, _ = IMPORT["prepare"](source, graph, {category + ".cnf"}, Path(work))
                print(json.dumps(count(graph, path)), flush=True)

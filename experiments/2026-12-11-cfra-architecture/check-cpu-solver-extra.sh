set -euo pipefail
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
export OMP_NUM_THREADS=4
python3 -u - <<'PY'
import csv,json,pathlib,runpy,subprocess
from tempfile import TemporaryDirectory
e=pathlib.Path("experiments/2026-12-11-cfra-architecture")
m=runpy.run_path(str(e/"run-more-pairs.py"))
root=m["ROOT"]; cfg=pathlib.Path("/root/cfpq-homka/CFG_bench")
out=root/"data/flpq-all/cpu-solver-five-20261221"
check=runpy.run_path(str(e/"check-fastmatrix-exports.py"))["check"]
known={r["graph"]:r for r in map(json.loads,(e/"compact-indexed-exact.jsonl").read_text().splitlines())}
with (out/"exact-extra.jsonl").open("x",buffering=1) as log:
 for name in ("avrora","luindex"):
  with TemporaryDirectory() as work:
   inputs,case,_=m["prepare"](name,pathlib.Path(work))
   graph,_,count=next(csv.reader(case.open()))
   rewrite=cfg/"data/grammars/java_points_to_rewritten.cnf"
   with case.open("w") as f:csv.writer(f).writerow([graph,str(rewrite),count])
   folder=pathlib.Path(work)/"export";folder.mkdir()
   r=subprocess.run([root/"build/fastmatrix-diagnostics/pairs_extractor","-c",case,"-o",folder],cwd=cfg,capture_output=True,text=True,timeout=300,check=True)
   text,=folder.glob("*.result")
   ref=known[name]["reference"]["exports"][0]
   path=root/ref["path"].removeprefix("/project/cfpq-gpu-research/")
   assert m["sha"](path)==ref["sha256"]
   check(root/"build/fastmatrix-diagnostics/check-large-reference",int(count),text,[path])
   print(json.dumps(dict(graph=name,expected=int(count),exact=True,reference_sha256=ref["sha256"],grammar_sha256=m["sha"](rewrite),graph_sha256=m["sha"](pathlib.Path(graph)))),file=log)
   print(name,"exact verified")
PY

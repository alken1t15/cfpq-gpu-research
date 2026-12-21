#!/usr/bin/env bash
# Run from the repository root with the archived stock CPU build and checked inputs.
set -euo pipefail
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
e=experiments/2026-12-11-cfra-architecture
d=data/flpq-all/cpu-reference-audit-20261221
mkdir -p "$d"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u - <<'PY'
import runpy, pathlib, os, json, csv, subprocess, time, resource
from tempfile import TemporaryDirectory
e=pathlib.Path('experiments/2026-12-11-cfra-architecture')
m=runpy.run_path(str(e/'run-more-pairs.py'))
root=m['ROOT']; cfg=pathlib.Path('/root/cfpq-homka/CFG_bench')
d=(root/'data/flpq-all/cpu-reference-audit-20261221')
binary=cfg/'build/cfg_bench'
with (d/'results.jsonl').open('x',buffering=1) as log:
 for name in ('tradebeans','tradesoap','go_hierarchy'):
  with TemporaryDirectory() as work:
   inputs,case,opts=m['prepare'](name,pathlib.Path(work))
   graph,rules,count=next(csv.reader(case.open()))
   if name=='go_hierarchy':
    cases={'standard':case}
   else:
    rewrite=cfg/'data/grammars/java_points_to_rewritten.cnf'
    c=pathlib.Path(work)/'rewritten.csv'
    with c.open('w') as f:csv.writer(f).writerow([graph,str(rewrite),count])
    cases={'standard':case,'rewritten':c}
   for n in range(2):
    for variant in (list(cases) if n==0 else list(reversed(cases))):
     p=cases[variant]
     print(name,variant,n,flush=True)
     start=time.perf_counter()
     def limit():resource.setrlimit(resource.RLIMIT_AS,(6400*2**20,6400*2**20))
     r=subprocess.run([binary,'-t','-a','CFL_adv','-efbl','-c',p],cwd=cfg,capture_output=True,text=True,timeout=300,preexec_fn=limit)
     rec=dict(graph=name,variant=variant,repeat=n,expected=int(count),wall_seconds=time.perf_counter()-start,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,grammar_sha256=m['sha'](pathlib.Path(next(csv.reader(p.open()))[1])), graph_sha256=m['sha'](pathlib.Path(graph)))
     print(json.dumps(rec),file=log);print(r.stdout,flush=True)
   if name=='go_hierarchy':
    print('hot',flush=True)
    env=os.environ.copy()
    r=subprocess.run([binary,'-r','10','--hot','-a','CFL_adv','-efbl','-c',case],cwd=d,capture_output=True,text=True,timeout=300,env=env)
    (d/'go-hot.txt').write_text(r.stdout+'\n'+r.stderr)
    print(r.stdout,flush=True)
PY

set -euo pipefail
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u - <<'PY'
import runpy, pathlib, os, json, csv, subprocess, time, resource, hashlib
from tempfile import TemporaryDirectory
e=pathlib.Path('experiments/2026-12-11-cfra-architecture')
m=runpy.run_path(str(e/'run-more-pairs.py'))
root=m['ROOT']; cfg=pathlib.Path('/root/cfpq-homka/CFG_bench')
d=(root/'data/flpq-all/cpu-reference-audit-20261221')
binary=cfg/'build/cfg_bench'
extractor=root/'build/fastmatrix-diagnostics/pairs_extractor'
def limit():resource.setrlimit(resource.RLIMIT_AS,(6400*2**20,6400*2**20))
with (d/'threads-exact.jsonl').open('x',buffering=1) as log:
 for name in ('tradebeans','tradesoap'):
  with TemporaryDirectory() as work:
   inputs,case,opts=m['prepare'](name,pathlib.Path(work))
   graph,rules,count=next(csv.reader(case.open()))
   rewrite=cfg/'data/grammars/java_points_to_rewritten.cnf'
   c=pathlib.Path(work)/'rewritten.csv'
   with c.open('w') as f:csv.writer(f).writerow([graph,str(rewrite),count])
   if name=='tradebeans':
    for threads in (1,4,8):
     env=dict(os.environ,OMP_NUM_THREADS=str(threads))
     start=time.perf_counter()
     r=subprocess.run([binary,'-t','-a','CFL_adv','-efbl','-c',c],cwd=cfg,capture_output=True,text=True,timeout=300,preexec_fn=limit,env=env)
     rec=dict(graph=name,variant='rewritten',threads=threads,wall_seconds=time.perf_counter()-start,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
     print(json.dumps(rec),file=log);print(threads,r.stdout,flush=True)
   hashes={}
   for variant,p in [('standard',case),('rewritten',c)]:
    folder=pathlib.Path(work)/variant
    folder.mkdir()
    r=subprocess.run([extractor,'-c',p,'-o',folder],cwd=cfg,capture_output=True,text=True,timeout=300,preexec_fn=limit)
    print(name,variant,r.returncode,r.stdout,flush=True)
    if r.returncode:raise RuntimeError(r.stderr)
    output,=folder.glob('*.result')
    pairs=sorted(tuple(map(int,line.split())) for line in output.open())
    assert len(pairs)==int(count)==len(set(pairs))
    h=hashlib.sha256()
    import struct
    for i,j in pairs:h.update(struct.pack('<II',i,j))
    hashes[variant]=h.hexdigest()
   print(json.dumps(dict(graph=name,exact_pairs=int(count),hashes=hashes,equal=len(set(hashes.values()))==1)),file=log)
PY

set -euo pipefail
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u - <<'PY'
import runpy, pathlib, os, json, csv, subprocess, time, resource
from tempfile import TemporaryDirectory
e=pathlib.Path('experiments/2026-12-11-cfra-architecture')
m=runpy.run_path(str(e/'run-more-pairs.py'))
m['QUERIES']['c_alias_analysis']='c_alias.cnf'
root=m['ROOT']; cfg=pathlib.Path('/root/cfpq-homka/CFG_bench')
d=(root/'data/flpq-all/cpu-reference-audit-20261221')
binary=cfg/'build/cfg_bench'
def limit():resource.setrlimit(resource.RLIMIT_AS,(6400*2**20,6400*2**20))
with (d/'c-alias.jsonl').open('x',buffering=1) as log:
 for name in ('arch','apache'):
  with TemporaryDirectory() as work:
   inputs,case,opts=m['prepare'](name,pathlib.Path(work))
   graph,rules,count=next(csv.reader(case.open()))
   rewrite=cfg/'data/grammars/c_alias_rewritten.cnf'
   c=pathlib.Path(work)/'rewritten.csv'
   with c.open('w') as f:csv.writer(f).writerow([graph,str(rewrite),count])
   for variant,p in ([('standard',case),('rewritten',c)] if name=='arch' else [('rewritten',c)]):
    start=time.perf_counter()
    r=subprocess.run([binary,'-t','-a','CFL_adv','-efbl','-c',p],cwd=cfg,capture_output=True,text=True,timeout=300,preexec_fn=limit)
    rec=dict(graph=name,variant=variant,expected=int(count),wall_seconds=time.perf_counter()-start,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,grammar_sha256=m['sha'](pathlib.Path(next(csv.reader(p.open()))[1])), graph_sha256=m['sha'](pathlib.Path(graph)))
    print(json.dumps(rec),file=log);print(name,variant,r.stdout,r.stderr,flush=True)
PY

set -euo pipefail
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u - <<'PY'
import runpy, pathlib, os, json, csv, subprocess, time, resource
from tempfile import TemporaryDirectory
e=pathlib.Path('experiments/2026-12-11-cfra-architecture')
m=runpy.run_path(str(e/'run-more-pairs.py'))
root=m['ROOT']; cfg=pathlib.Path('/root/cfpq-homka/CFG_bench')
d=(root/'data/flpq-all/cpu-reference-audit-20261221/hot')
d.mkdir()
(d/'results').mkdir()
with TemporaryDirectory() as work:
 inputs,case,opts=m['prepare']('go_hierarchy',pathlib.Path(work))
 for threads in (None,1,4,8):
  env=os.environ.copy()
  if threads:env['OMP_NUM_THREADS']=str(threads)
  r=subprocess.run([cfg/'build/cfg_bench','-r','10','--hot','-a','CFL_adv','-efbl','-c',case],cwd=d,capture_output=True,text=True,timeout=300,env=env)
  print(threads,r.stdout,r.stderr)
  assert r.returncode==0
  files=list((d/'results').glob('results_*.csv'))
  assert len(files)==1
  files[0].rename(d/f'go-{threads}.csv')
PY

set -euo pipefail
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u - <<'PY'
import runpy, pathlib, os, json, csv, subprocess, time, resource
from tempfile import TemporaryDirectory
e=pathlib.Path('experiments/2026-12-11-cfra-architecture')
m=runpy.run_path(str(e/'run-more-pairs.py'))

root=m['ROOT']; cfg=pathlib.Path('/root/cfpq-homka/CFG_bench')
d=(root/'data/flpq-all/cpu-reference-audit-20261221')
binary=cfg/'build/cfg_bench'
def limit():resource.setrlimit(resource.RLIMIT_AS,(6400*2**20,6400*2**20))
with (d/'java-extra.jsonl').open('x',buffering=1) as log:
 for name in ('gson','junit5','jython','jackson'):
  with TemporaryDirectory() as work:
   inputs,case,opts=m['prepare'](name,pathlib.Path(work))
   graph,rules,count=next(csv.reader(case.open()))
   rewrite=cfg/'data/grammars/java_points_to_rewritten.cnf'
   c=pathlib.Path(work)/'rewritten.csv'
   with c.open('w') as f:csv.writer(f).writerow([graph,str(rewrite),count])
   for variant,p in [('rewritten',c)]:
    start=time.perf_counter()
    r=subprocess.run([binary,'-t','-a','CFL_adv','-efbl','-c',p],cwd=cfg,capture_output=True,text=True,timeout=300,preexec_fn=limit)
    rec=dict(graph=name,variant=variant,expected=int(count),wall_seconds=time.perf_counter()-start,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,grammar_sha256=m['sha'](pathlib.Path(next(csv.reader(p.open()))[1])), graph_sha256=m['sha'](pathlib.Path(graph)))
    print(json.dumps(rec),file=log);print(name,variant,r.stdout,r.stderr,flush=True)
PY

set -euo pipefail
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u - <<'PY'
import runpy, pathlib, os, json, csv, subprocess, resource
from tempfile import TemporaryDirectory
e=pathlib.Path('experiments/2026-12-11-cfra-architecture')
m=runpy.run_path(str(e/'run-more-pairs.py'))
m['QUERIES']['c_alias_analysis']='c_alias.cnf'
checker=runpy.run_path(str(e/'check-fastmatrix-exports.py'))['check']
root=m['ROOT']; cfg=pathlib.Path('/root/cfpq-homka/CFG_bench')
d=(root/'data/flpq-all/cpu-reference-audit-20261221')
extractor=root/'build/fastmatrix-diagnostics/pairs_extractor'
verify=root/'build/fastmatrix-diagnostics/check-large-reference'
known={}
for f in ('compact-indexed-exact.jsonl','compact-indexed-large.jsonl'):
 for r in map(json.loads,(e/f).read_text().splitlines()):
  if r['graph'] in ('gson','jython','jackson','arch','apache'):
   exp=r['reference']['exports'][0]
   known[r['graph']]=(root/exp['path'].removeprefix('/project/cfpq-gpu-research/'),exp['sha256'])
r=next(r for r in map(json.loads,(e/'more-pairs-exact.jsonl').read_text().splitlines()) if r['graph']=='junit5')
known['junit5']=(root/'data/flpq-all/architecture-2026-12-11/more-pairs/exact/junit5/gpu.bin',r['exports']['gpu'])
def limit():resource.setrlimit(resource.RLIMIT_AS,(6400*2**20,6400*2**20))
with (d/'extra-exact.jsonl').open('x',buffering=1) as log:
 for name in ('gson','junit5','jython','jackson','arch','apache'):
  with TemporaryDirectory() as work:
   inputs,case,opts=m['prepare'](name,pathlib.Path(work))
   graph,rules,count=next(csv.reader(case.open()))
   rewrite=cfg/'data/grammars'/('c_alias_rewritten.cnf' if name in ('arch','apache') else 'java_points_to_rewritten.cnf')
   c=pathlib.Path(work)/'rewritten.csv'
   with c.open('w') as f:csv.writer(f).writerow([graph,str(rewrite),count])
   folder=pathlib.Path(work)/'export';folder.mkdir()
   r=subprocess.run([extractor,'-c',c,'-o',folder],cwd=cfg,capture_output=True,text=True,timeout=300,preexec_fn=limit)
   print(name,r.returncode,r.stdout,flush=True)
   rec=dict(graph=name,expected=int(count),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
   if r.returncode==0:
    output,=folder.glob('*.result')
    path,digest=known[name]
    assert m['sha'](path)==digest
    checker(verify,int(count),output,[path])
    rec.update(reference_export_sha256=digest,exact=True)
   print(json.dumps(rec),file=log)
PY

"""Resume only missing phases of a paired FLPQ run without repeating completed phases."""
import hashlib,json,os,re,runpy,subprocess,sys,time
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/flpq-all'
OUT=DATA/'gpu-pack-count-meta-memset-benchmark-avrora-runs'
EXPECTED=21532

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((OUT/'manifest.json').read_text())
for label in ('baseline','trial'):
 for rel,expected in manifest['builds'][label].items():
  if sha(ROOT/rel)!=expected: raise RuntimeError(f'{label} hash changed: {rel}')
libs={label:ROOT/next(rel for rel in manifest['builds'][label] if rel.endswith('libcubool.so')) for label in ('baseline','trial')}
bins={label:ROOT/next(rel for rel in manifest['builds'][label] if rel.endswith('/cfra')) for label in ('baseline','trial')}
envs={}
for label in ('baseline','trial'):
 env=dict(os.environ,LD_LIBRARY_PATH=str(libs[label].parent));env.pop('LD_PRELOAD',None)
 deps=subprocess.check_output(['ldd',str(bins[label])],env=env,text=True)
 if not any(row.split()[:3]==['libcubool.so','=>',str(libs[label])] for row in deps.splitlines()): raise RuntimeError(f'unexpected library: {label}')
 envs[label]=env
importer=runpy.run_path(str(ROOT/'scripts/check-gpu-flpq-data.py'))
reference=json.loads((DATA/'airflow-luindex-night/gpu-avrora/manifest.json').read_text())['inputs']
completed=[]
rows=[]
results=OUT/'results.jsonl'
for line in results.read_text().splitlines():
 row=json.loads(line);rows.append(row)
 if row.get('status')=='pass': completed.append((row['phase'],row['build']))
schedule=[('pair-4','baseline'),('pair-5','baseline'),('pair-5','trial')]
with TemporaryDirectory() as td:
 graph,grammars=importer['prepare'](DATA/'6.0.0/graph/avrora.tar.gz','avrora',{'java_points_to.cnf'},Path(td))
 actual={'graph.txt':sha(graph),'java_points_to.cnf':sha(grammars['java_points_to.cnf'])}
 if actual!=reference: raise RuntimeError('avrora input hashes changed')
 grammar=grammars['java_points_to.cnf']
 with results.open('a',buffering=1) as journal:
  for phase,label in schedule:
   if (phase,label) in completed: continue
   prefix=OUT/f'{phase}-{label}'
   stdout_path=prefix.with_suffix('.stdout');stderr_path=prefix.with_suffix('.stderr')
   for path in (stdout_path,stderr_path):
    if path.exists() and path.stat().st_size>0: raise RuntimeError(f'refusing to overwrite nonempty partial log {path.name}')
   command=[str(bins[label]),'--graph',str(graph),'--grammar',str(grammar),'--algo','incremental']
   print('START',phase,label,flush=True);start=time.monotonic();code=None
   with stdout_path.open('wb') as stdout,stderr_path.open('wb') as stderr:
    try: code=subprocess.run(command,env=envs[label],stdout=stdout,stderr=stderr,timeout=900).returncode
    except subprocess.TimeoutExpired: pass
   elapsed=time.monotonic()-start
   text=stdout_path.read_text(errors='replace');match=re.search(r'^#SEdges:\s*(\d+)\s*$',text,re.M)
   actual_pairs=int(match[1]) if match else None
   status='timeout' if code is None else 'pass' if code==0 and actual_pairs==EXPECTED else 'failure'
   row=dict(phase=phase,build=label,seconds=elapsed,expected=EXPECTED,actual=actual_pairs,exit_code=code,status=status,stdout=stdout_path.name,stderr=stderr_path.name)
   journal.write(json.dumps(row)+'\n');rows.append(row);completed.append((phase,label))
   print('END',phase,label,status,actual_pairs,f'{elapsed:.3f}s',flush=True)
   if status!='pass': raise SystemExit(1)

samples={label:[r['seconds'] for r in rows if r.get('build')==label and r.get('phase','').startswith('pair-') and r.get('status')=='pass'] for label in ('baseline','trial')}
if len(samples['baseline'])==5 and len(samples['trial'])==5:
 summary={label:{'samples':samples[label],'median':median(samples[label])} for label in samples}
 summary['baseline_over_trial']=summary['baseline']['median']/summary['trial']['median']
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
else: print('INCOMPLETE',len(samples['baseline']),len(samples['trial']),flush=True)

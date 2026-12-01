"""Capture matched current-HEAD luindex CUDA traces to compare kernel counts, not wall time."""
import json,os,runpy,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data/flpq-all'
OUT=DATA/'gpu-pack-count-meta-head-profile-luindex-pair2'
QUERY='java_points_to.cnf'; EXPECTED=9677
manifest=json.loads((DATA/'gpu-pack-count-meta-head-luindex-runs/manifest.json').read_text())

def sha(p):
 import hashlib
 return hashlib.sha256(p.read_bytes()).hexdigest()
for label in ('baseline','trial'):
 for rel,digest in manifest['builds'][label].items():
  if sha(ROOT/rel)!=digest: raise RuntimeError(f'{label} build hash changed: {rel}')
importer=runpy.run_path(str(ROOT/'scripts/check-gpu-flpq-data.py')); importer['verify_build']()
ref=json.loads((DATA/'airflow-luindex-night/gpu-luindex/manifest.json').read_text())['inputs']
OUT.mkdir()
with TemporaryDirectory() as td:
 graph,grammars=importer['prepare'](DATA/'6.0.0/graph/luindex.tar.gz','luindex',{QUERY},Path(td))
 actual={'graph.txt':sha(graph),QUERY:sha(grammars[QUERY])}
 if actual!=ref: raise RuntimeError('luindex input hashes mismatch')
 for label in ('baseline','trial'):
  binary=ROOT/next(p for p in manifest['builds'][label] if p.endswith('/cfra'))
  lib=ROOT/next(p for p in manifest['builds'][label] if p.endswith('libcubool.so'))
  env=dict(os.environ,LD_LIBRARY_PATH=str(lib.parent));env.pop('LD_PRELOAD',None)
  prefix=OUT/label
  command=['nsys','profile','--trace=cuda','--sample=none','--cpuctxsw=none',f'--output={prefix}',str(binary),'--graph',str(graph),'--grammar',str(grammars[QUERY]),'--algo','incremental']
  (OUT/f'{label}.manifest.json').write_text(json.dumps({'command':command,'inputs':actual,'builds':manifest['builds'][label],'timeout_seconds':900},indent=2)+'\n')
  with (OUT/f'{label}.stdout').open('wb') as so,(OUT/f'{label}.stderr').open('wb') as se:
   subprocess.run(command,env=env,stdout=so,stderr=se,timeout=900,check=True)
  if f'#SEdges: {EXPECTED}' not in (OUT/f'{label}.stdout').read_text(): raise RuntimeError(f'{label} answer mismatch')
  with (OUT/f'{label}.stats.csv').open('wb') as so,(OUT/f'{label}.stats.stderr').open('wb') as se:
   subprocess.run(['nsys','stats','--report=cuda_api_sum,cuda_gpu_kern_sum,cuda_gpu_mem_time_sum','--format=csv',str(prefix.with_suffix('.nsys-rep'))],stdout=so,stderr=se,timeout=600,check=True)
  print('PASS',label,'#SEdges=9677',flush=True)
print('Matched luindex CUDA traces saved locally; profiler time is not benchmarked.')

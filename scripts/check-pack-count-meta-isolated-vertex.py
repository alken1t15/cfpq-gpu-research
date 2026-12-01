"""Check packed metadata on a tiny graph with an isolated interior vertex."""
import json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/flpq-all'
BUILD_DIR=ROOT/'build/gpu-pack-count-meta-head-isolated-vertex'
BUILD_DIR.mkdir(parents=True,exist_ok=True)
GRAPH=BUILD_DIR/'graph.txt';GRAMMAR=BUILD_DIR/'grammar.cnf'
GRAPH.write_text('0 2 a\n2 0 a\n',encoding='utf-8')
GRAMMAR.write_text('S a\nS S S\nCount:\nS\n',encoding='utf-8')
manifest=json.loads((DATA/'gpu-pack-count-meta-head-luindex-runs/manifest.json').read_text())
for label in ('baseline','trial'):
 lib=ROOT/next(p for p in manifest['builds'][label] if p.endswith('libcubool.so'))
 binary=ROOT/next(p for p in manifest['builds'][label] if p.endswith('/cfra'))
 env=dict(os.environ,LD_LIBRARY_PATH=str(lib.parent));env.pop('LD_PRELOAD',None)
 cp=subprocess.run([str(binary),'--graph',str(GRAPH),'--grammar',str(GRAMMAR),'--algo','incremental'],env=env,capture_output=True,text=True,timeout=300)
 (BUILD_DIR/f'{label}.stdout').write_text(cp.stdout,encoding='utf-8')
 (BUILD_DIR/f'{label}.stderr').write_text(cp.stderr,encoding='utf-8')
 m=re.search(r'^#SEdges:\s*(\d+)\s*$',cp.stdout,re.M)
 vertices=re.search(r'^Graph:\s*(\d+) vertices',cp.stdout,re.M)
 actual=int(m[1]) if m else None
 if cp.returncode or not vertices or int(vertices[1])!=3 or actual!=4:
  raise RuntimeError(f'{label}: exit={cp.returncode}, vertices={vertices[1] if vertices else None}, pairs={actual}; stdout={cp.stdout}; stderr={cp.stderr}')
 print(label,'exit=0 vertices=3 isolated_id=1 #SEdges=4')

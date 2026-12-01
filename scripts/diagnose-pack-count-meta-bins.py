from pathlib import Path
import hashlib, json, shutil, subprocess, os, re
root=Path(__file__).resolve().parents[1]
data=root/'data/flpq-all'
base='2aa5641f217f9a4f1baff8c20e5a7ccb04f15794'
base_src=root/'build/gpu-pack-count-meta-bin-diag-baseline-src'
trial_src=root/'build/gpu-pack-count-meta-bin-diag-trial-src'
out=data/'gpu-pack-count-meta-bin-diagnostic'
for p in (base_src,trial_src):
 if p.exists(): raise RuntimeError(f'refusing to overwrite {p}')
shutil.copytree(root/'build/gpu-pack-count-meta-src',base_src,ignore=shutil.ignore_patterns('build','build-*','.git'))
shutil.copytree(root/'build/gpu-pack-count-meta-src',trial_src,ignore=shutil.ignore_patterns('build','build-*','.git'))
rel='cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h'
fill='cuBool/deps/nsparse-um/include/nsparse/detail/fill_nz.h'
for src in (base_src,trial_src):
 (src/fill).write_bytes(subprocess.check_output(['git','show',f'{base}:src/cfra/{fill}'],cwd=root))
base_header=subprocess.check_output(['git','show',f'{base}:src/cfra/{rel}'],cwd=root).decode()
(base_src/rel).write_text(base_header)
needle='''    exec_pwarp_row(c_col_idx, c_row_idx, a_col_idx, a_row_idx, b_col_idx, b_row_idx,
                   permutation_buffer, host_bin_offset, host_bin_size, products_per_row,
                   meta::filter<meta::pwarp_row, Borders...>);'''
logging='''    static size_t diagnostic_call = 0;
    std::cerr << "BIN " << diagnostic_call++ << " S";
    for (size_t i = 0; i < bin_count; ++i) std::cerr << ' ' << host_bin_size[i];
    std::cerr << " O";
    for (size_t i = 0; i < bin_count; ++i) std::cerr << ' ' << host_bin_offset[i];
    std::cerr << '\\n';

'''+needle
for src in (base_src,trial_src):
 h=src/rel; code=h.read_text()
 if code.count(needle)!=1: raise RuntimeError('instrumentation anchor not unique')
 h.write_text(code.replace(needle,logging))

args=['-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER=gcc-13','-DCMAKE_CXX_COMPILER=g++-13','-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc','-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11','-DCMAKE_CUDA_ARCHITECTURES=86','-DCUBOOL_WITH_CUDA=ON','-DCUBOOL_WITH_SEQUENTIAL=OFF','-DCUBOOL_BUILD_TESTS=OFF','-DCUBOOL_COPY_TO_PY_PACKAGE=OFF']
builds={}
for label,src in [('baseline',base_src),('candidate',trial_src)]:
 b=root/f'build/gpu-pack-count-meta-bin-diag-{label}'
 subprocess.run(['cmake','-S',str(src),'-B',str(b),*args],cwd=root,timeout=120,check=True,stdout=subprocess.DEVNULL)
 subprocess.run(['cmake','--build',str(b),'-j2'],cwd=root,timeout=360,check=True,stdout=subprocess.DEVNULL)
 builds[label]=b

if out.exists(): raise RuntimeError(f'refusing to overwrite {out}')
out.mkdir()
manifest=json.loads((data/'airflow-luindex-night/gpu-luindex/manifest.json').read_text())
importer=__import__('runpy').run_path(str(root/'scripts/check-gpu-flpq-data.py'))
with __import__('tempfile').TemporaryDirectory() as td:
 graph,grammars=importer['prepare'](data/'6.0.0/graph/luindex.tar.gz','luindex',{'java_points_to.cnf'},Path(td))
 actual={'graph.txt':hashlib.sha256(graph.read_bytes()).hexdigest(),'java_points_to.cnf':hashlib.sha256(grammars['java_points_to.cnf'].read_bytes()).hexdigest()}
 if actual!=manifest['inputs']: raise RuntimeError('input hashes mismatch')
 for label,b in builds.items():
  lib=b/'cuBool/cubool/libcubool.so'; exe=b/'cfra'; env=dict(os.environ,LD_LIBRARY_PATH=str(lib.parent)); env.pop('LD_PRELOAD',None)
  cmd=[str(exe),'--graph',str(graph),'--grammar',str(grammars['java_points_to.cnf']),'--algo','incremental']
  with (out/f'{label}.stdout').open('wb') as so,(out/f'{label}.stderr').open('wb') as se:
   p=subprocess.run(cmd,env=env,stdout=so,stderr=se,timeout=900)
  txt=(out/f'{label}.stdout').read_text()
  if p.returncode or '#SEdges: 9677' not in txt: raise RuntimeError(f'{label} failed: {p.returncode}')
  print(label,'exit',p.returncode,'answer 9677')
  (out/f'{label}.manifest.json').write_text(json.dumps({'build':str(b.relative_to(root)),'input_hashes':actual,'command':cmd,'exit_code':p.returncode},indent=2)+'\n')

lines={k:[x for x in (out/f'{k}.stderr').read_text().splitlines() if x.startswith('BIN ')] for k in builds}
idx=next((i for i,(a,b) in enumerate(zip(lines['baseline'],lines['candidate'])) if a!=b),None)
print('baseline_bin_records',len(lines['baseline']),'candidate_bin_records',len(lines['candidate']),'first_diff',idx)
if idx is not None:
 print('baseline',lines['baseline'][idx]); print('candidate',lines['candidate'][idx])

#!/usr/bin/env bash
set -euo pipefail
PYTHONPATH=scripts python3 - <<'PY'
import runpy, argparse, tempfile, fcntl, json, csv
from pathlib import Path
import flpq_runtime as rt, flpq_bench as b
compare=runpy.run_path("scripts/compare-gpu-flags.py")["compare"]
out=Path('build/block048').resolve()
build=Path('build/fast048').resolve()
out.mkdir()
with (rt.CACHE / "overnight-count-host-bins.lock").open("a") as lock:
 fcntl.flock(lock, fcntl.LOCK_EX)
 cases=rt.select(['atom','xz_field_sensitive_alias'])
 variants={key:argparse.Namespace(gpu_build=build,gpu_export=build/'cfra-pairs',gpu_options=flags,threads=4,gpu_cfg=rt.CFG,lib=rt.LIB,timeout=300,verify_pairs=True,vram=False,out=out) for key,flags in [('block','all,block'),('standard','all')]}
 b.write_json(out/'manifest.json',dict(sha256=b.binaries(variants['standard'],['gpu']),tasks=b.plan(cases,'gpu','original','match'),options={k:v.gpu_options for k,v in variants.items()}))
 with (out/'results.jsonl').open('x') as raw,(out/'summary.csv').open('x') as f:
  w=csv.writer(f,lineterminator='\n')
  w.writerow(['graph','mode','variant','s1','s2','s3','s4','s5','mean_s','sd_s'])
  for case in cases:
   task,=b.plan([case],'gpu','original','match')
   with tempfile.TemporaryDirectory(dir=out) as d:
    cfg=b.inputs(case,[task],rt.CFG,Path(d))['original']
    w.writerows(compare(variants['standard'],task,cfg,variants,raw))
PY

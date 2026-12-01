"""Build baseline and packed count_nz candidates from the current HEAD source tree."""
import hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/gpu-pack-count-meta-head-baseline-src'
TRIAL=ROOT/'build/gpu-pack-count-meta-head-trial-src'
REL='cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h'
if BASE.exists() or TRIAL.exists(): raise RuntimeError('refusing to overwrite existing source snapshots')
for src in (BASE,TRIAL): shutil.copytree(ROOT/'src/cfra',src,ignore=shutil.ignore_patterns('build','build-*','.git'))
header=TRIAL/REL
code=header.read_text()
replacements=(
    ("    util::resize_and_fill_zeros(bin_size, bin_count);\n"
     "    bin_offset.resize(bin_count);",
     "    bin_metadata.resize(2 * bin_count);\n"
     "    auto bin_size = bin_metadata.data();\n"
     "    auto bin_offset = bin_size + bin_count;\n"
     "    cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);"),
    ("row_per_bin = bin_size.data()", "row_per_bin = bin_size"),
    ("    thrust::exclusive_scan(bin_size.begin(), bin_size.end(), bin_offset.begin());\n\n"
     "    util::fill_zeros(bin_size, bin_count);",
     "    thrust::exclusive_scan(bin_size, bin_size + bin_count, bin_offset);\n\n"
     "    cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);"),
    ("bin_offset = bin_offset.data(),\n"
     "                      bin_size = bin_size.data(),", "bin_offset, bin_size,"),
    ("    const thrust::host_vector<index_type> host_bin_offset = bin_offset;\n"
     "    const thrust::host_vector<index_type> host_bin_size = bin_size;",
     "    const thrust::host_vector<index_type> host_metadata = bin_metadata;\n"
     "    const thrust::host_vector<index_type> host_bin_size(\n"
     "        host_metadata.begin(), host_metadata.begin() + bin_count);\n"
     "    const thrust::host_vector<index_type> host_bin_offset(\n"
     "        host_metadata.begin() + bin_count, host_metadata.end());"),
    ("  container_t<index_type> bin_size;\n"
     "  container_t<index_type> bin_offset;", "  container_t<index_type> bin_metadata;"),
)
for old,new in replacements:
    if code.count(old)!=1: raise RuntimeError(f'expected unique source anchor: {old[:80]!r}')
    code=code.replace(old,new)
if 'bin_offset = bin_offset.data()' in code or 'bin_size.data()' in code:
    raise RuntimeError('packed metadata accessors were not fully transformed')
header.write_text(code)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
args=['-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER=gcc-13','-DCMAKE_CXX_COMPILER=g++-13','-DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.4/bin/nvcc','-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-11','-DCMAKE_CUDA_ARCHITECTURES=86','-DCUBOOL_WITH_CUDA=ON','-DCUBOOL_WITH_SEQUENTIAL=OFF','-DCUBOOL_BUILD_TESTS=OFF','-DCUBOOL_COPY_TO_PY_PACKAGE=OFF']
builds={}
for label,src in [('baseline',BASE),('trial',TRIAL)]:
 b=ROOT/f'build/gpu-pack-count-meta-head-{label}'
 subprocess.run(['cmake','-S',str(src),'-B',str(b),*args],cwd=ROOT,timeout=120,check=True)
 subprocess.run(['cmake','--build',str(b),'-j2'],cwd=ROOT,timeout=360,check=True)
 builds[label]={str((b/'cfra').relative_to(ROOT)):sha(b/'cfra'),str((b/'cuBool/cubool/libcubool.so').relative_to(ROOT)):sha(b/'cuBool/cubool/libcubool.so')}
manifest={'source_commit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'baseline_source':'current src/cfra snapshot','candidate_change':'count_nz packed metadata, original cudaMemsetAsync reset','count_nz_header_sha256':sha(BASE/REL),'candidate_header_sha256':sha(TRIAL/REL),'builds':builds,'timeout_seconds':{'configure':120,'build':360}}
out=ROOT/'data/flpq-all/gpu-pack-count-meta-head-build';out.mkdir()
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))

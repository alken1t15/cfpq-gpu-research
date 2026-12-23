"""Reproduce the CPU subset from the project root using cached checked FLPQ inputs."""
import csv, json, os, re, subprocess, sys
from pathlib import Path
from hashlib import sha256
from statistics import stdev

here = Path(__file__).resolve().parent
cfg, lib, out = (Path(s).resolve() for s in sys.argv[1:4])
ref = json.loads((here.parent/'cpu-solver-five-builds.json').read_text())
cases = {r['graph']: r for r in map(json.loads,(here.parent/'cpu-solver-five.jsonl').read_text().splitlines())}
exe = cfg/'build/cfg_bench'
env = dict(os.environ, LD_LIBRARY_PATH=str(lib), OMP_NUM_THREADS='4')
env.pop('LD_PRELOAD', None)
def sha(p):
    return sha256(p.read_bytes()).hexdigest()
assert sha(exe)==ref['cpu']
for p,h in ref['libraries'].items():
    assert sha(lib/Path(p).name)==h
out.mkdir(parents=True,exist_ok='--only-export' in sys.argv)
java = {"sunflow": (15464,31914,16354,.15), "eclipse": (41383,80400,21830,.28),
        "batik": (60175,126178,45968,.48)}
if "--java" in sys.argv:
    import tarfile
    sys.path.insert(0,str(Path("scripts").resolve()))
    from flpq_runtime import DATA, CATALOG, fetch
    grammar = "java_points_to.cnf"
    registry = json.loads((DATA/"registry.json").read_text())["graphs"]
    for name,(n,m,count,seconds) in java.items():
        archive=DATA/"graph"/(name+".tar.gz")
        fetch(CATALOG+"graph/"+archive.name,archive,registry[name]["sha256"])
        cases[name]=dict(vertices=n,expected=count,grammar=grammar)
    if "--only-export" not in sys.argv:
        listing=out/"selection.csv"
        listing.write_text("graph,grammar,expected\n"+"".join(
            f"{g},{grammar},{v[2]}\n" for g,v in java.items()))
        subprocess.run([sys.executable,"scripts/prepare-cfg-bench.py","--case-list",listing,
                        "--out",out/"inputs","--pinned"],check=True,stdout=sys.stderr)
if "--only-export" not in sys.argv:
    selected = [('xz',30492,37173,.10),('nab',31215,37484,.16),('leela',47665,63996,.17),
                             ('luindex',18532,34750,.18),('avrora',24690,50392,.28),('gson',14114,34934,3.23)]
    repeats = 10
    if '--rdf' in sys.argv:
        selected = [('go_hierarchy',45007,980218,.03),('go',582929,2874874,.23)]
        repeats = 50
    if "--java" in sys.argv:
        selected=[(g,n,m,t) for g,(n,m,_,t) in java.items()]
    for name,n,m,seconds in selected:
        folder=out/name
        (folder/'results').mkdir(parents=True)
        case=cases[name]
        src=Path('build/bitmap-20261222/inputs')/name/'cfg'/name/(name+'.g')
        rules=cfg/'data/grammars'/case['grammar']
        if "--java" in sys.argv:
            src=out/"inputs"/name/(name+".g")
        else:
            assert sha(src)==case['cfg_bench_graph']
        if "--rdf" in sys.argv:
            assert sha(rules)=="17631e74dcdf0a15a66570966ba9c845108b312be22332467719f9086c1f7541"
        else:
            assert rules.read_text().splitlines()==(src.parent/rules.name).read_text().splitlines()
        graph=folder/src.name
        lines=src.read_text().splitlines()
        if rules.name=='aa.cnf':
            assert len(lines)==2*m and all('_r' in r.split()[2] for r in lines[1::2])
            lines=lines[::2]
        assert len(lines)==m and max(int(i) for r in lines for i in r.split()[:2])+1==n
        if name=='xz':
            original=cfg/'data/graphs/context_sensitive_data_flow/xz.g'
            assert sorted(r.split() for r in lines)==sorted(r.split() for r in original.read_text().splitlines())
            lines=original.read_text().splitlines()
        graph.write_text('\n'.join(lines)+'\n')
        (folder/rules.name).write_bytes(rules.read_bytes())
        (folder/'case.csv').write_text(f"{graph.name},{rules.name},{case['expected']}\n")
        proc=subprocess.run([exe,'-a','CFL_adv','-efbl','-c','case.csv','--hot','-r',str(repeats)],
                            env=env,cwd=folder,timeout=300,capture_output=True,text=True)
        for stream in ('stdout','stderr'):
            (folder/stream).write_text(getattr(proc,stream))
        proc.check_returncode()
        csvfile,=(folder/'results').glob('*.csv')
        rows=list(csv.DictReader(csvfile.open()))
        assert len(rows)==repeats and all(int(r['result'])==case['expected'] for r in rows)
        avg=float(re.search(r'Time elapsed \(avg\): ([\d.]+)',proc.stdout)[1])
        times=[int(r['time_ms']) for r in rows]
        assert 0<=avg-sum(times)/(1000*repeats)<.001001
        result=dict(graph=name,vertices=n,edges=m,grammar=rules.name,graph_sha256=sha(graph),grammar_sha256=sha(rules),
                    pairs=case['expected'],paper_c_s=seconds,mean_s=avg,ms=times,sd_ms=stdev(times))
        print(json.dumps(result),flush=True)

# Independent coordinate exports after the timed series.
extractor = Path('build/fastmatrix-diagnostics/pairs_extractor').resolve()
assert sha(extractor)==json.loads((here.parent/'fastmatrix-night-exact-builds.json').read_text())['extractor']
subprocess.run(['g++','-O2','-std=c++20','scripts/canonical-entries.cpp','-o',out/'canonical'],check=True)
exact={r['graph']:r for r in map(json.loads,(here.parent/'fill-rows-exact.jsonl').read_text().splitlines())}
for folder in sorted(out.iterdir()):
    if not (folder/'case.csv').exists(): continue
    subprocess.run([extractor,'-c','case.csv','-o','.'],cwd=folder,env=env,check=True,timeout=300,stdout=subprocess.DEVNULL)
    file,=folder.glob('*.result')
    with file.open('rb') as src:
        data=subprocess.check_output([out/'canonical',str(cases[folder.name]['vertices']),
                                      str(cases[folder.name]['expected'])],stdin=src)
    digest=sha256(data).hexdigest()
    if "--java" in sys.argv:
        import struct
        name=folder.name
        with tarfile.open(DATA/"graph"/(name+".tar.gz")) as archive:
            stream=archive.extractfile(f"{name}/queries/cfpq/java_points_to/results.mtx")
            lines=(line for line in stream if not line.startswith(b"%"))
            n,_,count,_=java[name]
            assert list(map(int,next(lines).split()))==[n,n,count]
            pairs=sorted(tuple(map(int,line.split())) for line in lines)
            assert len(pairs)==count and data==b"".join(struct.pack("<II",*pair) for pair in pairs)
    else:
        assert digest==exact[folder.name]['pairs_sha256']
    print(json.dumps(dict(graph=folder.name,exact=digest)),flush=True)

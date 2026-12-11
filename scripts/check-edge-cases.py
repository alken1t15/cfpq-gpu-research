"""Small declared-language checks; grammar semantics are explicit per fixture."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'experiments/2026-11-03-edge-cases'
CASES = [
    ('chain', '0 1 a\n1 2 a\n', 'S A\nA a\n', [(0, 1), (1, 2)]),
    ('epsilon_chain', '0 1 a\n', 'S A\nA\n', [(0, 0), (1, 1)]),
    ('epsilon_product', '0 1 a\n', 'S A B\nA\nB a\n', [(0, 1)]),
    ('epsilon_isolated_vertex', '0 2 a\n', 'S A\nA\n', [(0, 0), (1, 1), (2, 2)]),
    ('duplicates_loop', '0 0 a\n0 0 a\n0 1 a\n', 'S a\nS S S\n', [(0, 0), (0, 1)]),
    ('absent_terminal', '0 1 a\n', 'S b\n', []),
    # Same indexed language spelled explicitly and with README template syntax.
    ('indexed_explicit', '0 1 open_i_3\n1 2 close_i_3\n',
     'S open_i_3 close_i_3\n', [(0, 2)]),
    ('indexed_template', '0 1 open_i_3\n1 2 close_i_3\n',
     'S open_i close_i\n', [(0, 2)]),
    ('indexed_two_values', '0 1 open_i_3\n1 2 close_i_3\n2 3 open_i_7\n3 4 close_i_7\n',
     'S open_i close_i\n', [(0, 2), (2, 4)]),
    ('indexed_return_support', '0 1 a\n1 2 ret_i_3\n4 5 ret_i_7\n',
     'A a\nAR_i A ret_i\nS AR_i\n', [(0, 2)]),
    ('indexed_return_mutable', '0 1 a\n4 5 ret_i_7\n1 2 c\n',
     'A a\nret_i_7 c\nAR_i A ret_i\nS AR_i\n', [(0, 2)]),
    ('indexed_push_support', '0 1 psh_i_3\n4 5 psh_i_7\n1 2 a\n',
     'S a\nS#psh_i psh_i S\nT S#psh_i\n', [(0, 2)], 'T'),
    ('indexed_push_mutable', '4 5 psh_i_7\n0 1 b\n1 2 a\n',
     'S a\npsh_i_7 b\nS#psh_i psh_i S\nT S#psh_i\n', [(0, 2)], 'T'),
    ('name_projection_nested',
     '0 1 psh_i_1\n1 2 vpsh_i_2\n2 3 vpp_i_2\n3 4 pp_i_1\n7 7 unrelated\n',
     'S\nS Q S\nS V S\nS#psh_i psh_i S\nS#vpsh_i vpsh_i S\n'
     'Q S#psh_i pp_i\nV S#vpsh_i vpp_i\n', [(0, 4)], 'Q'),
    ('name_projection_mutable_consumer', '0 1 psh_i_1\n1 2 close\n',
     'S\npp_i_1 close\nS#psh_i psh_i S\nQ S#psh_i pp_i\n', [(0, 2)], 'Q'),
    ('name_projection_observed_symbol', '0 1 psh_i_1\n1 2 pp_i_1\n',
     'S\nS#psh_i psh_i S\nQ S#psh_i pp_i\n', [(0, 0), (1, 1), (2, 2)]),
    ('observed_input_label', '0 1 A\n3 4 unused\n', '', [(0, 1)], 'A'),
    ('overlapping_relation_seeds', '0 1 A\n0 2 A\n0 3 A\n0 4 A\n0 5 A\n0 1 a\n',
     'A a\n', [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5)], 'A'),
    ('shared_java_prefix', '0 1 link\n1 2 store_i_1\n2 3 tail\n',
     'Al link\nPTh tail\nst_PTh_i store_i PTh\nAl_store_i Al store_i\nAl_st_PTh_i Al st_PTh_i\n',
     [(0, 3)], 'Al_st_PTh_i_1'),
    ('shared_java_prefix_with_extra_seed', '0 1 link\n1 2 store_i_1\n2 3 tail\n4 2 seed\n',
     'Al link\nPTh tail\nst_PTh_i store_i PTh\nAl_store_i Al store_i\nAl_store_i_1 seed\n'
     'Al_st_PTh_i Al st_PTh_i\n', [(0, 3)], 'Al_st_PTh_i_1'),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gpu-build', type=Path, help='Run the CUDA build in this directory')
    parser.add_argument('--library-dir', type=Path, help='Override the CUDA library directory')
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    build = args.gpu_build.resolve() if args.gpu_build else ROOT / 'src/cfra/build-cpu-gcc13'
    env, backend = None, ['--cpu']
    if args.gpu_build:
        library = args.library_dir.resolve() if args.library_dir else build / 'cuBool/cubool'
        env = dict(os.environ, LD_LIBRARY_PATH=str(library))
        env.pop('LD_PRELOAD', None)
        backend = []
    results = []
    for name, edges, rules, pairs, *start in CASES:
        directory = args.out / name
        directory.mkdir(exist_ok=True)
        graph, grammar = directory / 'graph.txt', directory / 'grammar.cnf'
        graph.write_text(edges)
        grammar.write_text(rules + f'Count:\n{start[0] if start else "S"}\n')
        for algo in ('base', 'incremental', 'lazy'):
            run = subprocess.run([str(build / 'cfra'), '--graph', str(graph), '--grammar', str(grammar),
                                  '--algo', algo, *backend], env=env, capture_output=True, text=True, timeout=15)
            match = re.search(r'#SEdges:\s*(\d+)', run.stdout)
            actual = int(match.group(1)) if match else None
            results.append({'case': name, 'algo': algo, 'expected_pairs': pairs,
                'expected_count': len(pairs), 'actual': actual, 'exit_code': run.returncode,
                'passed': run.returncode == 0 and actual == len(pairs),
                'stdout': run.stdout, 'stderr': run.stderr})
            print(name, algo, len(pairs), actual, results[-1]['passed'])
    (args.out / 'results.json').write_text(json.dumps(results, indent=2))
    return 0 if all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())

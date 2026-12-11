"""Summarize how many intermediate coordinates structural difference removes."""
from argparse import ArgumentParser
import json
from pathlib import Path


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('stderr', type=Path)
    args = parser.parse_args()
    pairs = [tuple(map(int, line.split(';')[1:]))
             for line in args.stderr.read_text().splitlines() if line.startswith('CFRA_DELTA;')]
    if not pairs or any(not 0 <= stored <= candidate for candidate, stored in pairs):
        raise ValueError(f'No valid structural difference counters in {args.stderr}')
    print(json.dumps({
        'calls': len(pairs),
        'all_rejected_calls': sum(stored == 0 for candidate, stored in pairs),
        'no_rejected_calls': sum(candidate == stored for candidate, stored in pairs),
        'candidate_pairs': sum(candidate for candidate, stored in pairs),
        'new_pairs': sum(stored for candidate, stored in pairs),
        'rejected_pairs': sum(candidate - stored for candidate, stored in pairs),
    }, indent=2))


if __name__ == '__main__':
    main()

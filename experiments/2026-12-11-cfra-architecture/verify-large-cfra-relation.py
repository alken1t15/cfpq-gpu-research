"""Verify sorted CFRA binary exports against a large FLPQ coordinate matrix."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import tarfile

import numpy as np


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('member')
    parser.add_argument('exports', type=Path, nargs='+')
    args = parser.parse_args()
    digest = hashlib.sha256()
    market = hashlib.sha256()
    count = 0
    last = -1
    with tarfile.open(args.archive, 'r|gz') as archive:
        for member in archive:
            if member.name == args.member:
                break
        else:
            raise ValueError(f'No answer matrix named {args.member}')
        with archive.extractfile(member) as matrix:
            header = matrix.readline()
            if header.strip().lower() != b'%%matrixmarket matrix coordinate pattern general':
                raise ValueError('Expected a general MatrixMarket pattern matrix')
            market.update(header)
            line = matrix.readline()
            while line.startswith(b'%'):
                market.update(line)
                line = matrix.readline()
            market.update(line)
            rows, cols, expected = map(int, line.split())
            while chunk := matrix.read(4 << 20):
                if not chunk.endswith(b'\n'):
                    chunk += matrix.readline()
                market.update(chunk)
                values = np.fromstring(chunk.decode('ascii'), dtype='<u4', sep=' ').reshape((-1, 2))
                if not len(values):
                    continue
                ri, ci = values.T
                if np.any(ri >= rows) or np.any(ci >= cols):
                    raise ValueError('Catalog coordinate outside declared dimensions')
                keys = (ri.astype(np.uint64) << 32) | ci
                if int(keys[0]) <= last or np.any(keys[1:] <= keys[:-1]):
                    raise ValueError('Catalog matrix is not sorted and unique')
                last = int(keys[-1])
                count += len(values)
                digest.update(values.tobytes())
    if count != expected:
        raise ValueError(f'Expected {expected} pairs, got {count}')
    answer = digest.hexdigest()
    files = []
    for path in args.exports:
        with path.open('rb') as binary:
            actual = hashlib.file_digest(binary, 'sha256').hexdigest()
        if path.stat().st_size != expected * 8 or actual != answer:
            raise ValueError(f'Different relation in {path}')
        files.append({'path': str(path), 'sha256': actual})
    print(json.dumps({'pairs': count, 'answer_sha256': market.hexdigest(), 'exports': files}, indent=2))


if __name__ == '__main__':
    main()

"""Run serially from the private build directory; send CSV to stdout."""

import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys

DATA = Path(__file__).resolve().parents[2] / 'data'
NAMED = 'missmarple animals seasoning bob-ross zoo living a5 segments random50 nursery mushroom'.split()
METHODS = ('addextent', 'latticecbo', 'inclose5')


def run(method, data):
    try:
        p = subprocess.run(['./native', method], input=data, stdout=subprocess.PIPE, timeout=60)
    except subprocess.TimeoutExpired:
        return ['timeout60s'] + [''] * 11
    if p.returncode:
        return [f'exit{p.returncode}'] + [''] * 11
    fields = p.stdout.decode('ascii').strip().split(',')
    if len(fields) != 11 or not all(re.fullmatch(r'\d+(?:\.\d+)?', x) for x in fields if x):
        raise ValueError('unexpected native output')
    return ['ok', *fields]


def main():
    contexts = sys.argv[1:] or NAMED + sorted(p.stem for p in DATA.glob('r*-*.cxt'))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('context method status concepts edges batch median_ms ms1 ms2 ms3 ms4 ms5 ms6 ms7 sha256'.split())
    for context in contexts:
        if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]*', context):
            raise ValueError('bad context name')
        source = DATA / f'{context}.cxt'
        if source.is_symlink() or not source.is_file() or source.stat().st_size > 20000000:
            raise ValueError(f'missing or unsupported context: {context}')
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        for method in METHODS:
            writer.writerow([context, method, *run(method, data), digest])
            sys.stdout.flush()


if __name__ == '__main__':
    main()

"""Supplementary ODIS and Caspailleur runs. See rust-python.md for setup."""

import argparse
import csv
import hashlib
from pathlib import Path
import re
import signal
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

DATA = Path(__file__).resolve().parents[2] / 'data'
CONTEXTS = ('missmarple animals seasoning bob-ross zoo living a5 segments random50'.split()
            + [f'r{d}-00' for d in range(1, 10)] + ['nursery', 'mushroom'])
METHODS = {'odis': ['ODIS-NextClosure', 'ODIS-FCbO'], 'casp': ['Caspailleur-LCM'],
           'retry': ['ODIS-NextClosure', 'Caspailleur-LCM']}


def read_context(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', name):
        raise ValueError('bad context name')
    path = DATA / f'{name}.cxt'
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 4_000_000:
        raise ValueError(f'unsupported context: {name}')
    data = path.read_bytes()
    lines = data.splitlines()
    if len(lines) < 5 or lines[:2] != [b'B', b''] or lines[4]:
        raise ValueError(f'bad CXT header: {name}')
    n, m = map(int, lines[2:4])
    if not (0 < n <= 20000 and 0 < m <= 256 and len(lines) == 5 + n + m + n):
        raise ValueError(f'bad dimensions: {name}')
    if any(len(row) != m or not re.fullmatch(rb'[X.]+', row) for row in lines[-n:]):
        raise ValueError(f'bad incidence matrix: {name}')
    return data


def casp(data):
    from caspailleur import io, list_intents_via_LCM

    items = io.to_bitarrays(io.read_cxt(data.decode('ascii')))
    count = len(list_intents_via_LCM(items, min_supp=0, n_jobs=1))
    samples = []
    for _ in range(5):
        start = perf_counter_ns()
        intents = list_intents_via_LCM(items, min_supp=0, n_jobs=1)
        samples.append(perf_counter_ns() - start)
        if len(intents) != count:
            raise ValueError('inconsistent LCM counts')
        del intents
    return count, samples


def timeout(signum, frame):
    raise TimeoutError


def run(method, data, limit):
    try:
        if method == 'Caspailleur-LCM':
            signal.alarm(limit)
            try:
                count, samples = casp(data)
            finally:
                signal.alarm(0)
        else:
            child = subprocess.run(['./odis/target/release/odis_reference', method],
                                   input=data, stdout=subprocess.PIPE, timeout=limit, check=True)
            count, *samples = map(int, child.stdout.split())
    except (TimeoutError, subprocess.TimeoutExpired):
        return [f'timeout{limit}s'] + [''] * 7
    except subprocess.CalledProcessError as exc:
        return [f'exit{exc.returncode}'] + [''] * 7
    if count < 1 or len(samples) != 5 or min(samples) <= 0:
        raise ValueError('invalid measurements')
    return ['ok', count, median(samples), *samples]


def main(suite, contexts):
    limit = 150 if suite == 'retry' else 35  # wall seconds including warmup
    if suite == 'retry' and not contexts:
        contexts = ['mushroom']
    if suite in ('casp', 'retry'):
        signal.signal(signal.SIGALRM, timeout)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['dataset', 'algorithm', 'status', 'count', 'median_ns',
                     *(f'trial{i}_ns' for i in range(1, 6)), 'sha256'])
    for name in contexts or CONTEXTS:
        data = read_context(name)
        digest = hashlib.sha256(data).hexdigest()
        for method in METHODS[suite]:
            writer.writerow([name, method, *run(method, data, limit), digest])
            sys.stdout.flush()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite', choices=METHODS)
    parser.add_argument('contexts', nargs='*')
    args = parser.parse_args()
    main(args.suite, args.contexts)

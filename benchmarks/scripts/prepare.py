"""Prepare normalized CXT benchmarks from a local checkout cache, or fetch pinned originals."""
import csv
import hashlib
import io
from pathlib import Path
from random import Random
import sys
from urllib.request import urlopen
from zipfile import ZipFile

CACHE = Path(sys.argv[1]) if len(sys.argv) == 2 else None
SOURCES = {
    'contexts': 'fcatools/contexts/9306d256c8a212ffa0c60a52f883a516d8b87b58/contexts',
    'concepts': 'xflr6/concepts/e150d1a33d1d1d70ab59f8acc78f9147fabc926d/examples',
    'odis': 'domduerr/odis/aedbd4ef319cbae2ef27ad1b6ea9f157270ac720/test_data',
}
FILES = [
    ('missmarple', 'contexts', 'missmarple_en', 12, 6), ('animals', 'contexts', 'animals_en', 35, 11),
    ('seasoning', 'contexts', 'seasoningplanner_de', 56, 37), ('bob-ross', 'concepts', 'bob-ross', 403, 67),
    ('living', 'odis', 'living_beings_and_water', 8, 9), ('a5', 'odis', 'subgroups_a5', 31, 32),
    ('segments', 'concepts', 'segments', 143, 56), ('mushroom', 'concepts', 'mushroom', 8124, 119),
]


def read_source(path, url):
    if CACHE:
        raw = (CACHE / path).read_bytes()
    else:
        with urlopen(url, timeout=30) as stream:
            raw = stream.read(4_000_000)
    if len(raw) >= 4_000_000:
        raise ValueError('oversized source')
    return raw


def emit(key, rows, n, m, origin):
    if len(rows) != n or any(len(r) != m or set(r) - {'.', 'X'} for r in rows):
        raise ValueError(f'Invalid binary context: {key}')
    labels = [f'g{i}' for i in range(n)] + [f'a{i}' for i in range(m)]
    raw = ('\n'.join(['B', '', str(n), str(m), '', *labels, *rows]) + '\n').encode('ascii')
    digest = hashlib.sha256(raw).hexdigest()
    path = Path('data', key + '.cxt')
    if path.exists() and path.read_bytes() != raw:
        raise ValueError(f'Refusing to replace changed context: {key}')
    if not path.exists():
        path.write_bytes(raw)
    writer.writerow([key, n, m, sum(r.count('X') for r in rows), digest, origin])


def prepare():
    for name, repo, stem, n, m in FILES:
        url = f'https://raw.githubusercontent.com/{SOURCES[repo]}/{stem}.cxt'
        source = read_source(f"{repo}/{SOURCES[repo].split('/')[-1]}/{stem}.cxt", url)
        lines = source.splitlines()
        if lines[0] != b'B' or (int(lines[2]), int(lines[3])) != (n, m):
            raise ValueError(name)
        rows = [r.decode('ascii').upper() for r in lines[5+n+m:] if r]
        emit(name, rows, n, m, url)
    for name, number, n, m in [('zoo', 111, 101, 43), ('nursery', 76, 12960, 32)]:
        url = f'https://archive.ics.uci.edu/static/public/{number}/{name}.zip'
        with ZipFile(io.BytesIO(read_source(name + '.zip', url))) as archive:
            with archive.open(name + '.data') as stream:
                raw = stream.read(2_000_000)
        records = [r[int(name == 'zoo'):] for r in csv.reader(raw.decode('ascii').splitlines()) if r]
        if len(records) != n or any(len(r) != (17 if name == 'zoo' else 9) for r in records):
            raise ValueError(name)
        values = [(i, x) for i, col in enumerate(zip(*records)) for x in sorted(set(col))]
        emit(name, [''.join('X' if r[i] == x else '.' for i, x in values) for r in records], n, m, url)
    for d, m, count in [(5, 50, 1)] + [(d, 20, 50) for d in range(1, 10)]:
        for i in range(count):
            seed = 42 if m == 50 else 10000 + 100 * d + i
            rng = Random(seed)
            name = 'random50' if m == 50 else f'r{d}-{i:02}'
            rows = [''.join('X' if rng.random() < d/10 else '.' for _ in range(m)) for _ in range(50)]
            emit(name, rows, 50, m, f'Python Random({seed}); p={d/10}')


if __name__ == '__main__':
    Path('data').mkdir(exist_ok=True)
    with Path('data/manifest.csv').open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['dataset', 'n', 'm', 'incidences', 'sha256', 'source'])
        prepare()

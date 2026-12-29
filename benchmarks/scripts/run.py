"""Run serial batches, check completeness and summarize fastest-reference speedups."""
import csv
from hashlib import sha256
from pathlib import Path
from statistics import median
import subprocess
import sys

ENUM = ('next', 'fcbo', 'inclose')
LATTICE = tuple(e+'_'+o for e in ENUM for o in ('lindig','bordat'))
METHODS = (*ENUM, 'frontier', *LATTICE, 'sieve')
EXPECTED = {'missmarple': 13, 'animals': 35, 'seasoning': 532, 'bob-ross': 3463, 'zoo': 4579}


def inputs():
    with open('data/manifest.csv') as f:
        manifest = list(csv.DictReader(f))
    files = [Path('data', row['dataset']+'.cxt') for row in manifest]
    if len(set(files)) != 461 or len(files) != 461:
        raise ValueError('Incomplete suite')
    for path, row in zip(files, manifest):
        if path.parent != Path('data') or sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'Changed or invalid context: {path}')
    return files


def summarize(raw, summary, files, repetitions):
    observations = {str(p):{m:{} for m in METHODS} for p in files}
    sizes = {}
    with raw.open() as f:
        for row in csv.DictReader(f):
            path, method, trial = row['file'], row['method'], int(row['trial'])
            slots = observations[path][method]
            dims = int(row['concepts']), int(row['covers'])
            if dims != sizes.setdefault(path, dims) or trial in slots or float(row['ns']) <= 0:
                raise ValueError(row)
            slots[trial] = float(row['ns'])
    metrics = []
    with summary.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['dataset','concepts','covers',*[m+'_ns' for m in METHODS],
                         'fastest_enum','fastest_lattice','enum_speedup','lattice_speedup','enum_rounds_won','lattice_rounds_won'])
        for name, trials in observations.items():
            key = Path(name).stem
            if any(set(v) != set(range(repetitions)) for v in trials.values()):
                raise ValueError(f'Incomplete trials: {name}')
            if key in EXPECTED and sizes[name][0] != EXPECTED[key]:
                raise ValueError(f'Paper count mismatch: {name}')
            times = {m:median(v.values()) for m, v in trials.items()}
            fastest = min(ENUM, key=times.get)
            lattice = min(LATTICE, key=times.get)
            se = times[fastest]/times['frontier']
            sl = times[lattice]/times['sieve']
            we = sum(trials['frontier'][i] < min(trials[m][i] for m in ENUM) for i in range(repetitions))
            wl = sum(trials['sieve'][i] < min(trials[m][i] for m in LATTICE) for i in range(repetitions))
            writer.writerow([key,*sizes[name],*times.values(),fastest,lattice,f'{se:.6f}',f'{sl:.6f}',we,wl])
            metrics.append((key,se,sl,we,wl))
    for k, label in [(1,'enum'),(2,'lattice')]:
        ranked = sorted(metrics, key=lambda r:r[k])
        print(label, sum(r[k]>1 for r in ranked), '/', len(ranked), 'wins; worst:',
              [(r[0],round(r[k],3),r[k+2]) for r in ranked[:10]])


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv)>1 else 'confirm'
    if mode not in ('tune','confirm','summarize'):
        raise SystemExit('usage: uv run --no-project python scripts/run.py [tune|confirm|summarize]')
    files = inputs()
    tag = 'tune' if mode == 'tune' else 'confirm'
    output = Path('local')
    output.mkdir(exist_ok=True)
    raw = (Path('results') if mode == 'summarize' else output) / f'{tag}-raw.csv'
    if mode != 'summarize':
        with raw.open('w') as f:
            f.write('file,method,concepts,covers,trial,batch,ns\n')
            f.flush()
            subprocess.run(['./build/fca',mode,*files], stdout=f, check=True)
    summarize(raw, output / f'{mode}.csv', files, 3 if tag=='tune' else 11)

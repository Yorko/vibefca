"""Post-confirmation sensitivity check: all overlapping enumeration middle ranges."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
import subprocess
from run import ENUM, inputs


def recheck():
    paths = inputs()
    original = defaultdict(lambda: defaultdict(list))
    with open('results/confirm-raw.csv') as f:
        for row in csv.DictReader(f):
            original[row['file']][row['method']].append(float(row['ns']))
    cases = []
    for path in paths:
        t = original[str(path)]
        if min(sorted(t[m])[2] for m in ENUM) <= sorted(t['frontier'])[8]:
            cases.append(path)
    observed = defaultdict(lambda: defaultdict(list))
    Path('local').mkdir(exist_ok=True)
    with open('local/recheck.csv', 'w', newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['process','file','method','concepts','covers','trial','batch','ns'])
        for process in range(5):
            if not cases:
                return
            run = subprocess.run(['./build/fca','confirm',*cases], text=True, stdout=subprocess.PIPE, check=True)
            for row in csv.reader(run.stdout.splitlines()):
                w.writerow([process,*row])
                observed[row[0]][row[1]].append(float(row[-1]))
            cases = cases[1:]+cases[:1]
    for path in cases:
        t=observed[str(path)]
        if len(t)!=11 or any(len(v)!=55 for v in t.values()):
            raise ValueError(f'Incomplete recheck: {path}')
        def speed(a,b):
            return min(median(t[m][a:b]) for m in ENUM)/median(t['frontier'][a:b])
        print(path, 'pooled:', round(speed(0,55),4), 'by process:',
              [round(speed(i,i+11),4) for i in range(0,55,11)])


if __name__=='__main__':
    recheck()

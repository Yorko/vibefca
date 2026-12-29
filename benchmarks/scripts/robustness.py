"""Descriptive sensitivity checks for 11 interleaved rounds, not independent replications."""
import csv
from pathlib import Path
from statistics import geometric_mean, median
from run import ENUM, LATTICE, METHODS


def summarize():
    with open('results/confirm.csv') as f:
        result = {r['dataset']:r for r in csv.DictReader(f)}
    samples = {k:{m:[] for m in METHODS} for k in result}
    with open('results/confirm-raw.csv') as f:
        for r in csv.DictReader(f):
            samples[Path(r['file']).stem][r['method']].append(float(r['ns']))
    grouped = {}
    for name, record in result.items():
        group = 'p=0.'+name[1] if name[0]=='r' and name[1].isdigit() else name
        grouped.setdefault(group,[]).append(record)
    grouped['all'] = list(result.values())
    Path('local').mkdir(exist_ok=True)
    with open('local/robustness.csv','w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['group','workload','n','wins','min_x','median_x','geomean_x','max_x','weakest',
                    'min_paired_wins','separated_middle_ranges','min_middle_ratio'])
        for group, records in grouped.items():
            for phase, refs, target in [('enum',ENUM,'frontier'),('lattice',LATTICE,'sieve')]:
                ratio, wins, separation = {}, [], []
                for record in records:
                    key=record['dataset']
                    ts=samples[key]
                    if any(len(a)!=11 for a in ts.values()):
                        raise ValueError(key)
                    ratio[key]=min(median(ts[r]) for r in refs)/median(ts[target])
                    wins.append(sum(all(a < ts[r][i] for r in refs) for i,a in enumerate(ts[target])))
                    # A deliberately conservative contrast: third smallest reference
                    # against ninth smallest candidate. No distributional assumption.
                    separation.append(min(sorted(ts[r])[2] for r in refs)/sorted(ts[target])[8])
                    if abs(ratio[key]-float(record[phase+'_speedup']))>1e-5 or wins[-1]!=int(record[phase+'_rounds_won']):
                        raise ValueError('inconsistent run summary: '+key)
                vals=list(ratio.values())
                w.writerow([group,phase,len(vals),sum(v>1 for v in vals),
                            *(round(x,5) for x in (min(vals),median(vals),geometric_mean(vals),max(vals))),
                            min(ratio,key=ratio.get),min(wins),sum(x>1 for x in separation),round(min(separation),5)])


if __name__=='__main__':
    summarize()

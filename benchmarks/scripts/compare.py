"""Check upstream counts, provenance and sample medians against a completed run."""
import csv
from math import isclose
from pathlib import Path
from statistics import median


def rows(name):
    with Path(name).open() as f:
        return list(csv.DictReader(f))


manifest = {r['dataset']: r for r in rows('data/manifest.csv')}
summary = {r['dataset']: r for r in rows('results/confirm.csv')}
results = {}
for source in ('native', 'odis', 'casp', 'retry'):
    for r in rows(f'results/{source}.csv'):
        native = source == 'native'
        dataset = r['context' if native else 'dataset']
        method = r['method' if native else 'algorithm']
        if r['sha256'] != manifest[dataset]['sha256']:
            raise ValueError(('wrong input',dataset,method))
        if r['status'] != 'ok':
            print('Original attempt:', dataset, method, r['status'])
            continue
        if r['concepts' if native else 'count'] != summary[dataset]['concepts']:
            raise ValueError(('concept count',dataset,method))
        if r.get('edges') and r['edges'] != summary[dataset]['covers']:
            raise ValueError(('edge count',dataset,method))
        samples = [float(r[f'ms{i}']) for i in range(1,8)] if native else [float(r[f'trial{i}_ns']) for i in range(1,6)]
        mid = float(r['median_ms' if native else 'median_ns'])
        if not isclose(median(samples),mid,rel_tol=1e-8) or min(samples)<=0:
            raise ValueError(('bad median',dataset,method))
        results.setdefault(dataset,{})[method] = mid if native else mid/1e6

fields = ['inclose5','ODIS-NextClosure','ODIS-FCbO','Caspailleur-LCM','addextent','latticecbo']
if len(results)!=20 or any(set(v)!=set(fields) for v in results.values()):
    raise ValueError('incomplete upstream run')
Path('local').mkdir(exist_ok=True)
with open('local/upstream-ms.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['dataset','concepts','covers','frontier_ms',*fields[:4],'sieve_ms',*fields[4:]])
    for key,v in results.items():
        s=summary[key]
        w.writerow([key,s['concepts'],s['covers'],float(s['frontier_ns'])/1e6,
                    *(v[m] for m in fields[:4]),float(s['sieve_ns'])/1e6,*(v[m] for m in fields[4:])])
print('Verified 120 upstream timings and counts across 20 inputs.')

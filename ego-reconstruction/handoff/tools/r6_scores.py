"""Cross-check R6 score arithmetic and seal an existing review on explicit request.
This does not produce a reviewer, certify independence, or decide acceptance.
"""
import argparse, hashlib, json, math
from pathlib import Path

def need(ok, detail):
    if not ok:
        raise ValueError(detail)

def check(folder, labels, seal=False):
    names = ['blind_report.md', 'scores.json']
    if labels == 'K':
        names += ['reference.md', 'reference.json']
    files = {n: (folder/n).read_bytes() for n in names}
    need(files[names[0]].strip(), 'empty report')
    d = json.loads(files[names[1]])
    need(d['weights'] == [25,20,15,10,15,15], 'weights')
    rows = d['checks']
    need(rows and all(r[0] in range(6) and r[2] in (1,3) for r in rows), 'check fields')
    totals = {}
    for j, label in enumerate(labels):
        rates = []
        for k in range(6):
            a = [r for r in rows if r[0] == k]
            need(a and all(0 <= r[4+j] <= 1 for r in a), 'dimension '+str(k))
            rates.append(sum(r[2]*r[4+j] for r in a)/sum(r[2] for r in a))
        total = sum(x*y for x,y in zip(rates,d['weights']))
        declared = (d if labels == 'K' else d[label])['overall']['total']
        need(math.isclose(total,declared,abs_tol=1e-3), 'total '+label)
        totals[label] = total
    claim = {n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()}
    lock = folder/'review_lock.json'
    if seal:
        with lock.open('x',encoding='utf8') as f:
            json.dump(claim,f,indent=2)
    if lock.exists():
        need(json.loads(lock.read_text('utf8'))==claim,'review changed')
    return dict(rows=len(rows),totals=totals,locked=lock.exists())

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('labels',choices=['AB','XY','K'])
    ap.add_argument('--seal',action='store_true',help='Write review_lock.json once after an independent review')
    a = ap.parse_args()
    print(json.dumps(check(a.folder,a.labels,a.seal),indent=2))

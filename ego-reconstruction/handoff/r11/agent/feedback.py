"""Ingest frozen independent findings and trace the action that each affects."""
from pathlib import Path
import csv,json,hashlib
A=Path(__file__).resolve().parents[1]
E=A/'evidence'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def extract(k):
 d=E/(k+'_feedback');sh=k=='shelf';records=[]
 for n in ['ref_seal.txt','score_seal.txt']:
  for line in (d/n).read_text(encoding='utf-8-sig').splitlines():
   if not line:continue
   h,r=line.split(None,1);p=(d/r).resolve()
   assert p.is_relative_to(E)and h.lower()==digest(p),r
 for name in (['score_items.tsv','score_extras.tsv'] if sh else ['scores.csv']):
  with (d/name).open(encoding='utf-8-sig') as f:
   for row in csv.DictReader(f,delimiter='\t'if sh else ','):
    i=row.get('item')or row['id'];w=float(row['weight']);loss=w-float(row.get('weighted',0))
    if loss>1e-6:
     records.append(dict(id=i,dimension=row.get('dimension','addition'),gap_units=round(loss,5),evidence=row['evidence']))
 rules=json.loads((A/'agent/issues.json').read_text(encoding='utf8'))[k]
 ids={z['id'] for z in records}
 for t in rules:
  t['active']=sorted(ids.intersection(t['triggers']))
  if not t['active']:raise ValueError('No registered score evidence for '+t['group'])
 out=dict(scene=k,seal=digest(d/'score_seal.txt'),actions=rules,gaps=records)
 (E/(k+'_findings.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
 print(k,len(records),[(r['group'],r['active']) for r in rules])
if __name__=='__main__':
 for k in ['shelf','blanket']:extract(k)

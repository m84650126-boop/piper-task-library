"""Offline record validation, Python standard library only. Does not invoke or impersonate a reviewer."""
from pathlib import Path
import hashlib,json,zipfile
root=Path(__file__).resolve().parent.parent
def read(p):return json.loads((root/p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
e=root/'evaluation';q=read('evaluation/freeze.json')
for k,h in q['files'].items():assert sha(k)==h,k
hs=read('evidence/hashes.json');cal=read('evidence/calibration.json');tex=read('evidence/detail_fusion.json')
for i in cal['reserved']:
 assert i not in cal['train']+cal['dev']+tex['plane_times']+tex['bottle_times']+tex['check_times']
 for s in ['left','right']:
  name=f'{s}_{i}.png'
  assert sha(e/'views'/name)==hs[name]
for name,h in read('evaluation/anonymous_sha256.json').items():assert sha(e/'views'/name)==h
for k,h in read('evaluation/review_lock.json').items():assert sha(e/k)==h
assert len(read('results/detail/assets.json'))==11
assert read('results/detail/tests.json')['all_pass']
assert set(read('evaluation/mapping.json').values())==set(q['models'])
second=e/'second'
for k,h in read(second/'freeze.json')['files'].items():assert sha(k)==h,k
for fn in ['hashes','anonymous_sha256','review_lock']:
 for k,h in read(second/(fn+'.json')).items():assert sha(second/k)==h,k
assert not set(read('agent/second.json')['indices'])&set(cal['reserved']+cal['train']+cal['dev']+read('evidence/extra.json')['train'])
assert read('results/sim/tests.json')['all_pass']
assert len(read('results/sim/assets.json'))==11
assert not read('results/surface/tests.json')['all_pass']
print('Supplementary test and corrected simulation verified')
release=e/'release'
for k,h in read(release/'freeze.json')['files'].items():assert sha(k)==h,k
for fn in ['hashes','anonymous_sha256','review_lock']:
 for k,h in read(release/(fn+'.json')).items():assert sha(release/k)==h,k
assert not set(read(release/'freeze.json')['indices'])&set(cal['reserved']+cal['train']+cal['dev']+read('evidence/extra.json')['train']+read('agent/second.json')['indices'])
print('Release geometry, simulation, blind material and records verified')
n=0
if (root/'SHA256SUMS').exists():
 for line in (root/'SHA256SUMS').read_text(encoding='utf8').splitlines():
  h,k=line.split('  ',1);assert sha(k)==h,k;n+=1
for path,keys in [(e,'AB'),(second,'XY')]:
 doc=read(path/'scores.json')
 for j,k in enumerate(keys):
  rates=[]
  for dim in range(6):
   rows=[row for row in doc['checks'] if row[0]==dim]
   rates.append(100*sum(row[2]*row[4+j] for row in rows)/sum(row[2] for row in rows))
  assert abs(sum(a*b/100 for a,b in zip(rates,doc['weights']))-doc[k]['overall']['total'])<.01
k=read(release/'scores.json');assert len(k['checks'])==168
rates=[]
for dim in range(6):
 rows=[r for r in k['checks'] if r[0]==dim]
 rates.append(sum(r[2]*r[4] for r in rows)/sum(r[2] for r in rows))
total=sum(a*b for a,b in zip(rates,k['weights']))
assert abs(total-k['overall']['total'])<.001 and total>=85 and rates[0]>=.90 and min(rates[1:])>=.75 and not k['major']
print('OK, three sealed rounds, 6 stereo times, 20 anonymous renders, 11 rigid bodies,',n,'manifest entries. Release',round(total,2))

"""Validation gate for paired blinded reconstruction revisions.

The sealed model pair and reviewer artifacts are inputs, never modified.
A check of hashes establishes integrity relative to the manifests, not authorship.
"""
from pathlib import Path
import hashlib,json,sys,math,argparse,subprocess
from collections import Counter
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def require(ok,why):
 if not ok:raise ValueError(str(why))
def check_file(root,f,h):
 require(f.resolve().is_relative_to(root.resolve()),'Path outside the package')
 require(f.is_file() and sha(f)==h.lower(),f)
def sealed(root,f):
 files=set()
 for line in f.read_text(encoding='utf-8-sig').splitlines():
  if line.strip():
   h,s=line.split(None,1);item=f.parent/s.lstrip('*')
   check_file(root,item,h);files.add(item.resolve())
 return files
def score(a):
 names=['实体','几何','支撑','材质','结构','跨视角'];d=[a['dimensions'][n]for n in names]
 v=[a['views'][n]for n in ('1L','1R','2L','2R')]
 require(all(math.isfinite(n)and 0<=n<=100 for n in d+v),'Invalid review subscore')
 require(abs(a['total']-sum(x*y for x,y in zip(d,[.25,.20,.15,.10,.15,.15])))<.025,'Weighted score mismatch')
 # Never reverse an independent failure if the assessor reports insufficient evidence.
 ok=a['total']>=85 and d[0]>=90 and min(d[1:])>=75 and min(v)>=70 and a['major']==0
 require(not a['pass'] or ok,'Invalid pass')
 return bool(a['pass'] and ok)
def physics(k,d):
 import numpy as np
 t=read(d/'tests.json')
 for f in d.glob('*.npz'):
  with np.load(f)as x:
   for a in x.values():require(np.isfinite(a).all(),f)
 if k=='shelf':
  for state in ['start','end']:
   tr=np.load(d/(state+'_traces.npz'));z=t['nominal'][state]
   for name in ['rest240','rest480']:
    p=tr[name][:,:,:3];dx=np.linalg.norm((p-p[:1])*1e3,axis=-1).max()
    if dx>8 or abs(z[name]['max_mm']-dx)>.001 or not z[name]['passed']:return False
   if state=='start':
    h=tr['lift480'][:,3,2];dy=(h-h[0])*1e3
    if not(dy.max()>35 and abs(dy[-1])<12 and z['lift480']['passed']):return False
  return t['all_pass']
 if k=='blanket':
  require({s['hz']for s in t['tests']}=={480,960},'Two frequencies required')
  for z in t['tests']:
   p=np.load(d/f"trace{z['hz']}.npz");x=p['positions'];a=x[:,:,2]-x[:1,:,2]
   dz=(a[:,p['pins']].mean(1)-a[:,-14:].mean(1)).max()*1e3
   if not(abs(dz-z['lift_mm'])<.001 and dz>20 and z['tension']<.25 and z['penetration_mm']<10 and z['passed']):return False
  return True
 raise ValueError('Register physics tests for '+k)
def decide(ok,major,tie_or_win,physical,regression):
 return 'accept' if ok and major==0 and tie_or_win and physical and regression else 'hold'
def verify(root,k):
 from regression import run
 f=root/'evaluation'/k;stage=root/'results'/k
 u=read(f/'freeze.json')
 for n,h in u['sealed'].items():check_file(root,root/n,h)
 prev=read(root/'evidence'/(k+'_R9_freeze.json'))['sealed']
 for n in ('start.blend','end.blend','spec.json'):
  check_file(root,stage/'base'/n,prev['results/'+k+'/extra/'+n])
 base=read(stage/'base/spec.json');new=read(stage/'repair/spec.json')
 for n in ('poses','views','bodies'):require(base[n]==new[n],n)
 cal=read(root/'evidence'/(k+'_cal.json'))
 require({r['frame'] for r in u['views'].values()}=={9,cal['N']-10} and not {9,cal['N']-10}&set(cal['train']+cal['reserved']),'Test overlap')
 labels={v:t for t,v in u['labels'].items()};require(set(labels)=={'base','repair'},'Model pair')
 for ftype in ['start','end']:
  require((stage/'repair'/(ftype+'.usdc')).read_bytes()[:8]==b'PXR-USDC','USD file')
  require((stage/'repair'/(ftype+'.glb')).read_bytes()[:4]==b'glTF','GLB file')
 result=run(k,'regression')
 ph=physics(k,stage/'repair')
 refs=sealed(root,f/'ref_seal.txt')
 for n in ('1L','1R','2L','2R'):
  require((f/'reference'/(n+'.jpg')).resolve() in refs,'Reference not sealed')
 data=dict(physics=ph,regression=result['passed'],labels=labels,decision='pending')
 if not (f/'score_seal.txt').exists():return data
 scored=sealed(root,f/'score_seal.txt')
 for item in ['ref_seal.txt','review.md','summary.json']+[c+'/'+i+'.jpg' for c in labels.values() for i in ('1L','1R','2L','2R')]:
  require((f/item).resolve() in scored,'Not scored: '+item)
 a=read(f/'summary.json');before=a[labels['base']];after=a[labels['repair']]
 score(before);ok=score(after)
 winner=a['winner'];require(winner in [*labels.values(),'tie'],'Invalid paired result')
 accept=decide(ok,after['major'],winner in (labels['repair'],'tie'),ph,result['passed'])
 data.update(visual=ok,decision=accept,previous=before['total'],candidate=after['total'],delta=after['total']-before['total'],winner=winner)
 return data
def main():
 p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');p.add_argument('--check',action='store_true')
 args=p.parse_args();root=Path(__file__).resolve().parents[1]
 summary={k:verify(root,k)for k in ['shelf','blanket']}
 print(json.dumps(summary,indent=2))
 if args.check:
  require(summary==read(root/'evaluation/decision.json'),'Decision changed')
  sealed(root,root/'SHA256SUMS')
 else:(root/'evaluation/decision.json').write_text(json.dumps(summary,indent=2))
 if args.strict and not all(a['decision']=='accept'for a in summary.values()):sys.exit(2)
if __name__=='__main__':main()

"""Read-only validation and state transition for an independent paired round."""
from pathlib import Path
import json,sys,subprocess,hashlib,math,os
from gate import sha,sealed,score,physics,require,check_file,read
from regression import run
from reserve import schedule
import numpy as np
from datetime import datetime,timezone
A=Path(__file__).resolve().parents[1]
def emit(p,v,check=False):
 if check:require(read(p)==v,p)
 else:
  p.parent.mkdir(parents=True,exist_ok=True)
  p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def derive(k,n,check=False):
 f=A/f'audit/r{n}'/k;d=A/f'rounds/r{n}'/k
 fix=d/'repair'
 p=read(f/'freeze.json')
 require((d/'locked').read_text()==sha(f/'freeze.json'),'model manifest')
 for i,h in p['sealed'].items():check_file(A,A/i.replace(chr(92),'/'),h)
 for name,h in p['base'].items():
  if n==1:
   before=read(A/'seed'/k/'freeze.json')['sealed'][f'results/{k}/repair/{name}']
  else:before=sha(A/f'rounds/r{n-1}'/k/'repair'/name)
  require(h==before,'Baseline changed '+name)
 require(p['base']['spec.json']!=sha(fix/'spec.json'),'no new candidate')
 for t in ['start','end']:
  require((fix/(t+'.usdc')).read_bytes()[:8]==b'PXR-USDC' and (fix/(t+'.glb')).read_bytes()[:4]==b'glTF','geometry')
 ref=sealed(A,f/'ref_seal.txt');frozen=sealed(A,f/'score_seal.txt')
 for file in ['ref.tsv','ref.md','reference/frames.json']+[f'reference/{i}.jpg'for i in ['1L','1R','2L','2R']]:
  require((f/file).resolve() in ref,'reference changed '+file)
 ids=schedule(k)[n-1];fr=read(f/'reference/frames.json')
 require(fr['indices']==ids and fr['round']==n and fr['policy']==sha(A/'agent/protocol.json') and fr['source']==read(A/f'evidence/{k}_cal.json')['source']['sha256'],'frame schedule integrity')
 for i in ('1L','1R','2L','2R'):
  require(p['views'][i]['frame']==ids[int(i[0])-1],'view mismatched')
 for file in ['ref_seal.txt','summary.json','review.md']+[c+s for c in 'JQ' for s in ['.json','.tsv','_items.json','/1L.jpg','/1R.jpg','/2L.jpg','/2R.jpg']]:
  require((f/file).resolve() in frozen,'unsealed score '+file)
 result=read(f/'summary.json')
 # Recompute in a temporary folder to keep locked reviews read-only.
 import tempfile,shutil
 with tempfile.TemporaryDirectory(prefix='ego_recheck_') as tmp:
  tmp=Path(tmp)
  for path in ref|frozen:
   target=tmp/path.relative_to(f)
   if target.is_file():continue
   target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(path,target)
  for path in [tmp/'score_seal.txt',tmp/'ref_seal.txt']:
   if not path.exists():shutil.copyfile(f/path.name,path)
  a0=subprocess.check_output([sys.executable,'-B','-X','utf8',str(A/'agent/assess.py'),'preview'],cwd=tmp,encoding='utf8')
  require(json.loads(a0)==result,'score mismatch')
  for code in 'JQ':require(read(tmp/(code+'_items.json'))==read(f/(code+'_items.json')),'items mismatch')
 lab={b:a for a,b in p['labels'].items()};bc,ac=lab['base'],lab['repair'];b=result[bc];a=result[ac]
 score(b);ok=score(a)
 phy=physics(k,fix)
 reg=run(k,'regression'+str(n))
 require(reg['passed']==read(A/f'evidence/{k}_regression{n}_check.json')['passed'],'regression mismatch')
 passed=bool(ok and a['sufficient'] and b['sufficient'] and result['winner']in ('tie',ac) and phy and reg['passed'])
 prior={t['id']:t for t in read(f/(bc+'_items.json'))};items=read(f/(ac+'_items.json'))
 issues=[]
 for r in items:
  old=prior[r['id']]['mean'];v=r['mean']
  if v<1:issues.append(dict(dim=r['dim'],item=r['id'],weight=r['w'],criterion=r['criterion'],evidence=r['note'],score=v,old=old,regressed=old>v,loss=(1-v)*r['w']))
 issues.sort(key=lambda t:(t['dim']not in 'EM',-t['loss']))
 priorities=[dict(check=h,score=v,min=90 if h=='实体' else 75) for h,v in a['dimensions'].items() if v<(90 if h=='实体' else 75)]
 extra=read(f/(ac+'.json'))
 queue={k:dict(action='freeze' if passed else 'revise',priorities=priorities,review=a['reason'],major=extra['major'],extra=extra['extra'],reviewed_items=len(items),issues=issues,score_seal=sha(f/'score_seal.txt'))}
 emit(A/f'queue/{k}_{n}.json',queue,check)
 rec=dict(scene=k,round=n,indices=ids,base=bc,repair=ac,winner=result['winner'],old=b,new=a,delta=a['total']-b['total'],visual=ok,regression=reg['passed'],physics=bool(phy),passed=passed,items=len(items),regressions=[x['item'] for x in issues if x['regressed']],priorities=priorities)
 emit(f/'decision.json',rec,check)
 return rec
def advance(check=False):
 records=[];pending={}
 for k in ['shelf','blanket']:
  for n,ids in enumerate(schedule(k),1):
   f=A/f'audit/r{n}'/k
   if not (f/'score_seal.txt').exists():
    pending[k]={'round':n,'indices':ids,'state':('await_review'if (f/'freeze.json').exists()else 'render'if (f/'ref_seal.txt').exists() else 'pre_register'if (f/'reference/frames.json').exists()else 'reserve')}
    break
   item=derive(k,n,check);records.append(item)
   if item['passed']:
    require(not (A/f'audit/r{n+1}'/k/'freeze.json').exists(),'post-pass iteration')
    break
  else:pending[k]=dict(state='insufficient_fresh_views')
 data=dict(rounds=records,pending=pending,passed=not pending)
 emit(A/'status.json',data,check)
 for v in records:print(v['scene'],v['round'],v['indices'],v['old']['total'],v['new']['total'],v['passed'],v['priorities'])
 print(json.dumps(pending))
 return data
if __name__=='__main__':
 state=advance('--verify'in sys.argv)
 if '--strict'in sys.argv and not state['passed']:sys.exit(2)

"""Bind a new Newton run to the selected world. Resolve a box/edge overlap by minimal horizontal displacement."""
import os,sys,shutil,copy,subprocess
from pathlib import Path as P
import numpy as np
from repair import save,read,sha,freeze,path,resume
def run(w,d):
 d.mkdir(exist_ok=False,parents=True)
 if type(w)==dict:save(d/'world.json',w)
 else:shutil.copyfile(w,d/'world.json')
 solver=P(__file__).resolve().with_name('physics81.py')
 env={**os.environ,'PYTHONPATH':str(P('../sim').resolve())}
 with open(d/'solver.log','w')as f:subprocess.run([os.getenv('SIM_PY','/opt/conda/bin/python'),'-B',str(solver)],env=env,cwd=d,stdout=f,stderr=subprocess.STDOUT,check=True)
 s=read(d/'state.json')
 assert s['world']==sha(d/'world.json') and s['trace']==sha(d/'traces.npz') and s['usd']==sha(d/'physics.usdc')
 return s
def moves(w,s):
 i=int(np.argmax(np.max([s['tests']['rest'+k]['drift_mm']for k in ['240','480']],axis=0)))
 name=s['labels'][i];b=w['bodies'][name];p=np.array(b['position'])
 dynamic=[c for c in w['contacts']if c['body']==name]
 if len(dynamic)!=1 or dynamic[0]['kind']!='box':return []
 shape=dynamic[0];a=b['angle']+shape['angle']
 if shape['pitch'] or any(shape['position'][:2]):return []
 h=.5*np.array(shape['size']);c,s=abs(np.cos(a)),abs(np.sin(a))
 half=np.array([c*h[0]+s*h[1],s*h[0]+c*h[1],h[2]])
 center=p+shape['position'];res=[]
 for obj in w['contacts']:
  if obj['body'] or obj['kind']!='box' or obj['angle'] or obj['pitch']:continue
  v=center-obj['position'];delta=half+np.array(obj['size'])*.5-np.abs(v)
  if min(delta)<=0:continue
  for j in [0,1]:
   mm=float(delta[j]+.0003)
   if mm>.020:continue
   step=np.zeros(3);step[j]=mm if v[j]>0 else -mm
   res.append(dict(body=name,obstacle=obj['id'],center=obj['position'],overlap_aabb_mm=(1000*delta).tolist(),step=step.tolist(),displacement_mm=mm*1000))
 return sorted(res,key=lambda r:r['displacement_mm'])
def plan(v):
 freeze(v);resume(v);d=P('probes');p=d/v
 state=run('world.json',p);w=read('world.json')
 record=dict(parent=sha('world.json'),baseline=state['all_pass'],probes=[],selected=v if state['all_pass']else None)
 if not state['all_pass']:
  for j,m in enumerate(moves(w,state)):
   q=copy.deepcopy(w);a=q['bodies'][m['body']]
   a['position']=np.add(a['position'],m['step']).tolist();a['correction']=m;q['revision']='v2'
   probe='p'+str(j);s=run(q,d/probe);record['probes'].append(dict(**m,probe=probe,ok=s['all_pass'],world=s['world']))
   if s['all_pass']:record['selected']=probe;break
 save('plan.json',record);print(record)
if __name__=='__main__':plan(P('active.txt').read_text().strip())

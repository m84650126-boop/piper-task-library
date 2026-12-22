from pathlib import Path as P
import hashlib,os,json,sys,time
def read(p):return json.loads(P(p).read_text('utf8'))
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def save(p,x):
 p=P(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.tolist()),'utf8')
def need(x,msg):
 if not x:raise ValueError(msg)
def split(n,used,rounds=3):
 guard=set(used);groups=[]
 for r in range(rounds):
  times=[]
  for f in (.035,.51,.965):
   candidates=[t for t in range(n) if abs(t/(n-1)-f)<.14 and min(abs(t-j) for j in guard)>2]
   need(candidates,'insufficient independent timestamps, use another recording')
   i=min(candidates,key=lambda j:abs(j/(n-1)-f));times.append(i);guard.add(i)
  groups.append(times)
 return groups
def cameras(cal,reg,i,side):
 import numpy as np
 from scipy.spatial.transform import Rotation
 v=cal['T'][side][i];fit=reg['coordinate_fit'];T=np.eye(4);B=np.asarray(fit['basis'])
 T[:3,:3]=B.T@Rotation.from_quat(v[4:]).as_matrix()
 T[:3,3]=B.T@(np.array(v[1:4])-fit['origin'])
 return dict(T=T.tolist(),K=np.reshape(cal['K'][side],(3,3)).tolist(),frame=i,eye=side)
def case_dirs():return [P('runs')/k for k in read('cases.json')]
def views(ts):return [(t,eye)for n,t in enumerate(ts)for eye in (('left','right')if n==0 else ('left',))]

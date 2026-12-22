import os,sys,json,hashlib,shutil
from pathlib import Path as P
from datetime import datetime,timezone
def now():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(P(p).read_text('utf8'))
def save(p,data):
 p=P(p);p.parent.mkdir(exist_ok=True,parents=True)
 temp=p.with_suffix(p.suffix+'.tmp');temp.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),'utf8');temp.replace(p)
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb')as f:
  for s in iter(lambda:f.read(1<<20),b''):h.update(s)
 return h.hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def scenes():
 cfg=read('cases.json')
 need(cfg and all(k.isalnum() for k in cfg),'anonymous codes')
 return [P('runs')/k for k in cfg]
def views(ts):return [(i,e)for j,i in enumerate(ts)for e in (['left','right']if j==0 else ['left'])]
def layout(a):
 axes=['xyz'.index(i) for i in a['axes']]
 return axes+[3-sum(axes)]
def project(p,t,k):
 import numpy as np
 x=(p-t[:3,3])@(t[:3,:3]@k.T)
 return (x[...,:2]/np.maximum(x[...,2:],1e-5)).astype('f'),x[...,2]
def camera(cal,reg,i,eye):
 import numpy as np
 from scipy.spatial.transform import Rotation
 v=cal['T'][eye][i];f=reg['coordinate_fit'];R=np.asarray(f['basis']).T;T=np.eye(4)
 T[:3,:3]=R@Rotation.from_quat(v[4:]).as_matrix();T[:3,3]=R@(np.array(v[1:4])-f['origin'])
 return dict(T=T.tolist(),K=np.reshape(cal['K'][eye],(3,3)).tolist(),frame=i,eye=eye)
def grid(a,h,w):
 import numpy as np
 l,b,r,t=a['box'];x,y,z=layout(a);p=np.empty((h,w,3),'f')
 p[:,:,x]=l+(np.arange(w)+.5)*(r-l)/w;p[:,:,y]=(t-(np.arange(h)+.5)*(t-b)/h)[:,None];p[:,:,z]=a['depth']
 return p

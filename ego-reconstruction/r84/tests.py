"""No GPU or recording required."""
import sys,tempfile
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent/'code'))
from proposal import *
from partition import group,rays,guard,lock
from metrics import frame_metrics
import numpy as np,gates
q=read('code/policy.json');src=read('decisions.json')['start']
assert not select(dict(x=dict(objective=1,safe=False)),{})
assert not select(dict(x=dict(objective=104,safe=True),y=dict(objective=10,safe=True)),dict(x=100,y=100))
assert select(dict(x=dict(objective=90,safe=True)),dict(x=100))
assert policy(2,src)==policy(2,src[::-1])and policy(2,src)!=policy(1,src)
assert gates.visual({},q['visual'])['status']==gates.physical({},q['physical'],'rigid')['status']=='BLOCK'
a=np.zeros((64,64,3),'uint8');b=frame_metrics(a,a,np.ones((64,64),bool));assert b['mae']==0 and b['ssim']==1
with tempfile.TemporaryDirectory(dir=P.cwd()) as w:
 r=P(w);g,s=group(180,[0,6,10],[61,122]);assert s
 data=dict(groups=g,registered=False,train=[0,6,10],history=[61,122])
 save(r/'split.json',data);lock(r);assert guard(r)==data;assert len(rays(data,g[0]))==3
 data['train'].append(g[0][0]);save(r/'split.json',data)
 for trial in [0,1]:
  if trial:lock(r)
  try:guard(r)
  except ValueError:continue
  raise AssertionError('tamper or overlap was accepted')
print('split, tamper, leakage, optimizer, regression, missing evidence and metrics OK')

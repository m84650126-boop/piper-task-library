from partition import *
import subprocess
from concurrent.futures import ThreadPoolExecutor
def prepare(r):
 q=guard(r)
 with open('logs/'+r.name+'-anchor','w') as log:
  subprocess.run([os.getenv('BLENDER','/opt/blender/blender'),'-b','-t','7','--factory-startup','--python-exit-code','15','-P','code/anchor_mesh.py','--',str(r)],stdout=log,stderr=subprocess.STDOUT,check=True)
if __name__=='__main__':
 base=[r for r in scenes()if read('cases.json')[r.name]['source']=='registered']
 with ThreadPoolExecutor(2)as pool:list(pool.map(prepare,base))
 from anchor_splat import load
 from metrics import compose
 for r in base:
  q=guard(r);d=r/'comparison';state=load(r/'anchor/gaussians.npz');p=read(r/'anchor_policy.json')
  records={}
  for i,e in [(f,'left')for f in q['dev']]+sum([rays(q,g)for g in q['groups']],[]):
   k=e+'_'+str(i);records[k]=compose(r,d,q['cameras'][k],k,state,p)
  save(r/'reference.json',dict(views=records,hashes={v.name:sha(v)for v in d.glob('*.png')}))
  print('reference done',r)

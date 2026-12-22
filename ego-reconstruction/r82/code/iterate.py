"""Round driver. Only aggregate audit categories cross the review boundary."""
from common82 import *
from concurrent.futures import ThreadPoolExecutor
import subprocess,numpy as np,cv2
from datetime import datetime,timezone
utc=lambda:datetime.now(timezone.utc).isoformat()
here=P(__file__).resolve().parent
def score(root,tag):
 q=read(root/'split.json');items=[];seg=[]
 for i in q['dev']:
  fn='left_'+str(i)+'.png';im=cv2.imread(str(root/tag/fn));h,w=im.shape[:2]
  obs=cv2.resize(cv2.imread(str(root/'dev'/fn)),(w,h),interpolation=3)
  e=cv2.absdiff(im,obs).mean(2);y,x=np.indices((h,w))
  border=(x<w*.18)|(x>w*.82)|(y<h*.18)|(y>h*.82)
  items.append(dict(frame=i,full=float(e.mean()),border=float(e[border].mean())))
  for f in (root/'seed/masks'/str(i)).glob('*.png'):
   region=cv2.imread(str(f),0)>0
   if region.any():seg.append(float(e[region].mean()))
 full=float(np.mean([x['full']for x in items]));worst=max(x['full']for x in items)
 edge=float(np.mean([x['border']for x in items]));obj=float(np.mean(seg))if seg else full
 return dict(frames=items,full=full,worst=worst,border=edge,instance=obj,objective=.40*full+.25*edge+.20*worst+.15*obj)
def policy(index,data):
 fields=['occlusion','structure','materials']
 need(len(data)>0 and all(set(e)==set(fields)and all(type(v)is int and 0<=v<=3 for v in e.values())for e in data),'issues must be severities 0..3 only')
 o,s,m=[max(e[f]for e in data)for f in fields]
 return dict(tag='r'+str(index),micro=.10+.05*m,response=min(.96,.28+.10*m+.12*(index-1)),geometry=min(1.,.20+.16*s+.10*(index-1)),fill_method='directional'if index>1 and o else 'harmonic',robust=bool(o and index>1),gain=1.035,detail=bool(index>1 and s+m),issues=dict(zip(fields,[o,s,m])),parent_review=data)
def process(root,tag,cmd,name,physics=False):
 env=dict(os.environ);env['PYTHONPATH']=env['SIM_DIR']if physics else str(here)+os.pathsep+env.get('PYTHONPATH','')
 with open('logs/'+root.name+'_'+tag+'_'+name,'w')as log:
  subprocess.run(cmd,cwd=(root/tag)if physics else None,env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
def blender(root,tag,kind):
 process(root,tag,[os.getenv('BLENDER','/opt/blender/blender'),'-b','-t','8','--factory-startup','--python-exit-code','14','-P',str(here/'render82.py'),'--',str(root),tag,kind],kind)
def solver(root,tag):
 process(root,tag,[os.getenv('SIM_PY','/opt/conda/bin/python'),'-B',str(here/'physics.py')],'physics',True)
def evaluate(root,tag,index):
 d=root/tag
 dev=score(root,tag);save(d/'metrics.json',dev)
 s=read(d/'state.json')
 need(s['world']==sha(d/'world.json')and s['trace']==sha(d/'traces.npz')and s['usd']==sha(d/'physics.usdc'),'solver mismatch')
 keep={p.name:sha(p)for p in d.glob('*')if p.is_file()}
 seal=dict(round=index,files=keep,split=sha(root/'split.json'),policy=sha('rounds/'+tag+'.json'),time=utc(),code={p.name:sha(p)for p in here.glob('*.py')})
 save(d/'seal.json',seal)
 print(root,tag,dev['objective'],'solver',s['all_pass'],flush=True)
def start(index):
 need(__debug__ and 1<=index<=read(here/'protocol.json')['rounds'],'budget')
 prior=P('audit')/('r'+str(index-1))/'issues.json';data=read(prior)
 if index>1:
  rec=read(prior.with_name('feedback.json'));need(rec['issues']==sha(prior) and not rec['stop'],'invalid review or already passed')
 p=policy(index,data);tag=p['tag'];p['start']=utc();p['feedback_sha']=sha(prior)
 need(not P('rounds',tag+'.json').exists(),'round already launched')
 save('rounds/'+tag+'.json',p)
 subprocess.run([sys.executable,str(here/'operators.py'),'rounds/'+tag+'.json'],check=True)
 with ThreadPoolExecutor(max_workers=4)as pool:
  jobs=[pool.submit(f,*args)for r in case_dirs()for f,args in [(blender,(r,tag,'build')),(solver,(r,tag))]]
  for j in jobs:j.result()
 for root in case_dirs():evaluate(root,tag,index)
 previous=read('champion.json')['tag']if P('champion.json').exists()else 'base'
 cmp={r.name:[score(r,t)['objective']for t in [previous,tag]]for r in case_dirs()}
 ok=all(read(r/tag/'state.json')['all_pass']for r in case_dirs())and all(b<=a*1.03 for a,b in cmp.values())and sum(b-a for a,b in cmp.values())<0
 val=dict(tag=tag if ok else previous,previous=previous,proposal=tag,promoted=ok,objectives=cmp)
 save('rounds/'+tag+'_decision.json',val);save('champion.json',val)
 with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(lambda r:blender(r,tag,'review'),case_dirs()))
 from review_pack import pack
 pack(index)
 save('rounds/'+tag+'_ready.json',dict(time=utc()))
if __name__=='__main__':start(int(sys.argv[1]))

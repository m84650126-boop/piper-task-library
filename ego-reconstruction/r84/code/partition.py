from common import *
import numpy as np,cv2
from scipy.spatial.transform import Rotation
def group(n,train,old,nr=3,guard=2):
 other=set(old)-set(train)
 for strict in [True,False]:
  used=set(train);groups=[]
  if strict:used|=other
  for step in range(nr):
   times=[]
   for section in np.array_split(np.arange(n),3):
    ok=[int(i)for i in section if i not in other and all(abs(i-p)>guard for p in used)]
    if not ok:break
    target=section[round((.50,.16,.84)[step]*(len(section)-1))]
    t=min(ok,key=lambda x:abs(x-target));times.append(t);used.add(t)
   if len(times)!=3:break
   groups.append(times)
  if len(groups)==nr:return groups,strict
 raise ValueError('insufficient fresh timestamps')
def camera_map(poses,K,selection):return {'left_'+str(i):dict(T=poses[i].tolist(),K=K.tolist(),frame=i,eye='left')for i in selection}
def registered(root,x):
 src=P(x['prev']).resolve();a=src/'r1';m=read(a/'seal.json');cfg=read(src/'split.json')
 need(sha(src/'split.json')==m['split'],'reference drift')
 for f,h in m['files'].items():need(sha(a/f)==h,'asset drift')
 archive=P(x['record']);cal=read(archive/'evidence'/(archive.name+'_cal.json'))
 reg=read(src/'seed/registration.json');need(cal['source']['sha256']==cfg['source']==reg['raw'],'wrong recording')
 history=sorted(set(cfg['history']+sum(cfg['groups'],[])))
 groups,strict=group(cfg['n'],cfg['train'],history)
 cams={e+'_'+str(i):camera(cal,reg,i,e)for i in cfg['train']+sum(groups,[])for e in ['left','right']}
 for k,path in read(src/'private.json').items():need(sha(path)==cfg['streams'][k],'stream drift')
 for f,h in read((src/'anchor').resolve().parent/'training.json').items():need(sha(src/'dev'/f)==h,'training drift')
 root.mkdir(parents=True)
 (root/'anchor').symlink_to(a,target_is_directory=True);(root/'dev').symlink_to((src/'dev').resolve(),target_is_directory=True)
 for name in ['private.json','surfaces.json','alignment.json']:shutil.copy(src/name,root/name)
 shutil.copy(src.parents[1]/'rounds/r1.json',root/'anchor_policy.json')
 save(root/'split.json',dict(n=cfg['n'],registered=True,source=cfg['source'],history=history,wh=cfg['wh'],train=cfg['train'],dev=cfg['dev'],groups=groups,strict=strict,cameras=cams,anchor=sha(a/'seal.json'),streams=cfg['streams'],time=now()))
 print(root,groups,strict)
def lock(root):
 save(root/'lock.json',dict(split=sha(root/'split.json'),protocol=sha('code/protocol.json'),time=now()))
def guard(root):
 lock=read(root/'lock.json');q=read(root/'split.json')
 need(sha(root/'split.json')==lock['split']and sha('code/protocol.json')==lock['protocol'],'split drift')
 prior=set(q['train'])
 for g in q['groups']:
  for f in g:
   need(f not in q['history']and all(abs(f-i)>2 for i in prior),'leak')
   prior.add(f)
 return q
def rays(q,group):return views(group)if q['registered']else [(f,'left')for f in group]
if __name__=='__main__':
 for r in scenes():
  x=read('cases.json')[r.name]
  if x['source']=='registered':registered(r,x);lock(r);guard(r)

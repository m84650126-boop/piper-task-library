"""Create a write-once input manifest. This module never decodes withheld images."""
from common import *
import numpy as np
from scipy.spatial.transform import Rotation
def split(pos,forbidden,nr=3,guard=2):
 n=len(pos);prior=set(forbidden);out=[];survey=[]
 def novelty(i):
  m=pos[sorted(prior)];mm=np.linalg.norm(m[:,:3,3]-pos[i,:3,3],axis=-1)*1000
  deg=np.degrees(Rotation.from_matrix(m[:,:3,:3]@pos[i,:3,:3].T).magnitude());j=(mm+5*deg).argmin()
  return float(mm[j]+5*deg[j]),[float(mm[j]),float(deg[j])]
 for r in range(nr):
  group=[];dist=[]
  for sector in np.array_split(np.arange(n),3):
   good=[int(i)for i in sector if min(abs(int(i)-j)for j in prior)>guard]
   need(good,'not enough new guarded views')
   i=max(good,key=lambda i:novelty(i)[0]);dist.append(novelty(i)[1]);group.append(i);prior.add(i)
  out.append(group);survey.append(dist)
 return out,survey
def lock(root):
 x=read('cases.json')[root.name];src=P(x['legacy']).resolve();rec=P(x['record']).resolve();tag=src/'r2'
 q=read(src/'split.json');reg=read(src/'seed/registration.json');cal=read(rec/'evidence'/(rec.name+'_cal.json'))
 need(reg['raw']==cal['source']['sha256']==q['source']==sha(rec/'input'/(rec.name+'.mcap')),'input source')
 s=read(tag/'seal.json');need(sha(src/'split.json')==s['split'],'split changed')
 for n,h in s['files'].items():need(sha(tag/n)==h,'R8.2 asset mismatch')
 for n,h in read(src/'training.json').items():need(sha(src/'dev'/n)==h,'training input changed')
 for e,path in read(src/'private.json').items():need(sha(path)==q['streams'][e],'stream mismatch')
 protocol=read('code/protocol.json')
 prior=sorted(set(q['history']+q['train']+q['dev']+sum(q['groups'],[])))
 poses=np.array([camera(cal,reg,i,'left')['T']for i in range(q['n'])])
 groups,dist=split(poses,prior,protocol['rounds'],protocol['guard'])
 need(set(q['dev'])<=set(q['train']),'dev mismatch')
 cams={e+'_'+str(i):camera(cal,reg,i,e)for i in q['train']+sum(groups,[])for e in ['left','right']}
 for i in q['train']:
  key='left_'+str(i);need(np.allclose(cams[key]['T'],q['cameras'][key]['T']),'pose drift')
 for i in sum(groups,[]):need(cal['T']['left'][i][0]==cal['T']['right'][i][0],'sync')
 root.mkdir(exist_ok=False,parents=True)
 save(root/'split.json',dict(n=q['n'],source=q['source'],wh=q['wh'],train=q['train'],dev=q['dev'],history=prior,groups=groups,nearest_mm_deg=dist,cameras=cams,anchor=sha(tag/'seal.json'),streams=q['streams'],protocol=sha('code/protocol.json'),time=now()))
 save(root/'surfaces.json',reg['atlases'])
 for f,p in [('dev',src/'dev'),('anchor',tag),('seed',src/'seed')]: (root/f).symlink_to(p,target_is_directory=True)
 shutil.copy(src/'private.json',root/'private.json')
 print(root,groups,dist)
if __name__=='__main__':
 for r in scenes():lock(r)
 save('locked.json',{r.name:sha(r/'split.json')for r in scenes()})

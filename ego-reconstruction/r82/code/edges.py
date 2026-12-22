"""Search for displaced, shared room boundaries by projecting metric candidate edges.
Depth and motion guards are applied before the paired image test. No semantic labels."""
from common82 import *
from fuse82 import project
from operators import match
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
def edge_votes(points,cam,img,depth):
 uv,z=project(points,cam);uv*=.5
 tangent=np.gradient(uv,axis=1);ln=np.linalg.norm(tangent,axis=2)
 normal=np.stack([-tangent[:,:,1],tangent[:,:,0]],axis=2)/np.maximum(.01,ln[:,:,None])
 a,b=[cv2.remap(img,uv+normal*i,None,cv2.INTER_LINEAR)for i in [-3,3]]
 response=np.abs(a-b)
 h,w=img.shape
 valid=(z>.09)&(ln>1)&(uv[:,:,0]>6)&(uv[:,:,1]>6)&(uv[:,:,0]<w-6)&(uv[:,:,1]<h-6)
 seen=cv2.remap(depth,uv,None,cv2.INTER_NEAREST)
 valid&=(seen==0)|(seen>z-.055)
 agree=valid&(abs(seen-z)<.055)
 count=valid.sum(1)
 score=(np.clip(response-7,0,45)*valid).sum(1)/np.maximum(count,20)
 score[count<16]=0
 return score,agree.sum(1)
def boundaries(root,out,q,w,reg,scale,prior):
 cat=read(root/'base/catalog.json');frames=[];found=[];audit=[]
 for i in q['train']:
  cam=q['cameras'][f'left_{i}'];T=np.array(cam['T'],'f')
  xyz=np.load(root/'dev'/f'{i}.npz')['xyz']
  depth=(xyz-T[:3,3])@T[:3,2];depth[~np.any(xyz,axis=2)]=0
  im=cv2.imread(str(root/'dev'/f'left_{i}.png'),0)
  frames.append((cam,cv2.resize(im,depth.shape[::-1],interpolation=3).astype('f'),depth,T[:3,3]))
 for j,p in enumerate(w['parts']):
  if p['body']or p['kind']!='box' or p.get('angle') or p['material']in reg['atlases']:continue
  size=np.array(p['size']);center=np.array(p['position'])
  if max(size)<.38 or sorted(size)[1]<.13:continue
  obj=match(p,cat)
  cols=[v for v in w['contacts']if v['body']==None and v['position']==p['position']and v['size']==p['size']]
  if not cols or not obj or any(a['name']==obj['name']for a in prior):continue
  best=None
  for axis in range(3):
   other=[k for k in range(3)if k!=axis]
   if size[axis]<.12 or max(size[other])<.35:continue
   for direction in [-1,1]:
    face=center.copy();face[axis]+=direction*size[axis]/2
    # Never move a face through a potential dynamic support.
    if any(np.all(abs(np.array(o['position'])-face)<np.where(np.arange(3)==axis,.26,size*.5+.105))for o in w['bodies'].values()):continue
    steps=np.linspace(-1,1,61)*min(size[axis]*.28,.094)
    for line in other:
     if size[line]<.35:continue
     cross=3-axis-line
     for side in [-1,1]:
      base=face.copy();base[cross]+=side*size[cross]*.5
      pts=np.zeros((len(steps),100,3),'f')+base.astype('f')
      pts[:,:,axis]+=direction*steps[:,None]
      pts[:,:,line]+=size[line]*np.linspace(-.495,.495,100)
      votes=[]
      for cam,im,depth,eye in frames:
       if (eye[axis]-face[axis])*direction<0 or (eye[cross]-base[cross])*side<0:continue
       strength,support=edge_votes(pts,cam,im,depth)
       if strength.max()>4:votes.append((strength,support))
      if len(votes)<2:continue
      a,d=map(np.array,zip(*votes))
      a=gaussian_filter1d(a,1.2,axis=1)
      robust=np.median(a,axis=0)*.5+np.mean(a,axis=0)*.5
      penalty=abs(steps)*35;idx=np.argmax(robust-penalty)
      step=steps[idx]*scale;gain=robust[idx]-robust[30]-penalty[idx]
      corroborated=int(((a[:,idx]>a[:,30]+2)&(a[:,idx]>5)).sum())
      evidence=dict(index=j,axis=axis,sign=direction,delta_m=step,gain=gain,agreement=corroborated,views=len(a),stereo_hits=int(d[:,idx].sum()))
      audit.append(evidence)
      if abs(step)<.004 or gain<2.3 or corroborated<max(2,.42*len(a))or d[:,idx].sum()<12:continue
      if not best or gain>best['gain']:best=evidence
  if not best:continue
  axis=best['axis'];size[axis]+=best['delta_m'];center[axis]+=best['delta_m']*best['sign']/2
  p.update(size=size.tolist(),position=center.tolist())
  for v in cols:v.update(size=p['size'],position=p['position'])
  found.append(dict(name=obj['name'],size=p['size'],position=p['position'],evidence=best))
 save(out/'edges.json',dict(candidates=audit,selected=found))
 return found

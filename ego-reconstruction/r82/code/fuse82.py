"""Depth-tested static surface recovery in calibrated object coordinates.
The input seed supplies UV extents. No color priors, labels, crops or clip-specific geometry.
"""
from common82 import *
import numpy as np,cv2,warnings
from scipy.ndimage import distance_transform_edt as edt
cv2.setNumThreads(3)
def project(p,cam):
 t=np.array(cam['T'],'f');k=np.array(cam['K'],'f');x=(p-t[:3,3])@(t[:3,:3]@k.T)
 return x[...,:2]/np.maximum(.001,x[...,2:]),x[...,2]
def uvpoints(a,h,w):
 l,b,r,t=a['box'];i,j=['xyz'.index(s)for s in a['axes']]
 p=np.empty((h,w,3),'f');p[:,:,i]=l+(np.arange(w)+.5)*(r-l)/w
 p[:,:,j]=(t-(np.arange(h)+.5)*(t-b)/h)[:,None];p[:,:,3-i-j]=a['depth']
 return p
def sample(points,imgs,xyz,cams):
 (a,z),(b,_)=map(lambda c:project(points,c),cams)
 rows,cols=imgs[0].shape[:2]
 ix=np.rint(a*.5).astype('i');x,y=ix[:,:,0],ix[:,:,1]
 inside=(z>.08)&(x>1)&(y>1)&(x<cols//2-2)&(y<rows//2-2)
 inside&=(b[:,:,0]>2)&(b[:,:,1]>2)&(b[:,:,0]<cols-2)&(b[:,:,1]<rows-2)
 x=x.clip(0,cols//2-1);y=y.clip(0,rows//2-1)
 observed=xyz[y,x]
 delta=np.linalg.norm(observed-points,axis=-1)
 tol=np.clip(.0045+.012*z**2,.005,.025)
 a,b=[cv2.remap(im,u,None,cv2.INTER_LINEAR).astype('i')for im,u in zip(imgs,[a,b])]
 photo=np.abs(a-b).mean(2)
 good=inside&(delta<tol)&(photo<39)
 weak=inside&(delta<tol*1.55)&(photo<17)
 v=((a*3+b)/4).astype('uint8')
 return v,good,weak
def complete(missing,src,method):
 if not missing.any():return src.copy()
 if missing.all():raise ValueError('empty surface')
 idx=edt(missing,return_distances=False,return_indices=True)
 a=src[tuple(idx)].astype('f');out=a.copy()
 # Multi-scale normalized convolution followed by boundary-constrained harmonic relaxation.
 m=(~missing).astype('f');x=src.astype('f')*m[...,None]
 pyramids=[(m,x)]
 while min(m.shape)>4:
  m=cv2.pyrDown(m);x=cv2.pyrDown(x);pyramids.append((m,x))
 fill=None
 for m,x in reversed(pyramids):
  est=x/np.maximum(m[:,:,None],.00001)
  if fill is None:fill=np.where((m>1e-4)[:,:,None],est,src[~missing].mean(0)).astype('f')
  else:fill=cv2.resize(fill,m.shape[::-1],interpolation=cv2.INTER_LINEAR)
  weight=np.minimum(1,m*3)[:,:,None]
  for _ in range(4):fill=weight*est+(1-weight)*cv2.blur(fill,(5,5))
 if method=='directional':
  # Continue opposing edges when both endpoints agree, otherwise keep the smooth estimate.
  best=np.full(missing.shape,42.)
  for swap in [False,True]:
   bad=missing.T if swap else missing
   rgb=src.transpose(1,0,2) if swap else src
   x=np.arange(bad.shape[1])[None,:];l=np.maximum.accumulate(np.where(bad,-1,x),axis=1);r=np.minimum.accumulate(np.where(bad,bad.shape[1],x)[:,::-1],axis=1)[:,::-1]
   i,j=np.where(bad&(l>=0)&(r<bad.shape[1]));a,b=l[i,j],r[i,j]
   va=rgb[i,a].astype('f');vb=rgb[i,b].astype('f');score=abs(va-vb).mean(1)+.05*(b-a)
   y,x=(j,i) if swap else (i,j);accept=score<best[y,x];best[y[accept],x[accept]]=score[accept]
   z=(j-a)/np.maximum(1,b-a);edge=va+(vb-va)*z[:,None]
   fill[y[accept],x[accept]]=.75*edge[accept]+.25*fill[y[accept],x[accept]]
 out[missing]=fill[missing]
 return np.clip(out,0,255).astype('uint8')
def reduce(data):
 # Median across instants, not across two eyes. Reject a minority transient or specular peak.
 imgs,strong,weak=map(np.array,zip(*data));num=strong.sum(0)
 take=strong|((num<2)[None,:,:]&weak&(weak.sum(0)[None,:,:]>=3))
 with warnings.catch_warnings():
  warnings.simplefilter('ignore')
  vals=imgs.astype('f');vals[~take]=np.nan;med=np.nanmedian(vals,axis=0)
  dev=np.abs(vals-med).mean(-1);mad=np.nanmedian(dev,axis=0)
  inlier=take&(dev<=np.clip(2.4*mad+5,10,40)[None,:,:])
  counts=inlier.sum(0);score=dev+np.where(strong,0,6)
  id=np.where(inlier,score,999).argmin(0)
  yy,xx=np.indices(id.shape);ref=imgs[id,yy,xx]
  rgb=np.nan_to_num(med*.66+ref*.34).astype('uint8')
  return dict(raw=rgb,counts=counts.astype('uint8'),source=np.where(counts,id,-1).astype('int16'),mad=np.nan_to_num(mad).astype('f'),strict=num.astype('uint8'))
def fit(root):
 q=read(root/'split.json');reg=read(root/'seed/registration.json');d=root/'cache';d.mkdir(exist_ok=True)
 manifest=read(root/'training.json')
 for n,h in manifest.items():need(sha(root/'dev'/n)==h,'training corruption')
 # Standard plane descriptors, with independent arrays for each surface.
 tasks=[]
 for n,a in reg['atlases'].items():
  h,w=cv2.imread(str(root/'seed'/a['file'])).shape[:2]
  tasks.append((n,uvpoints(a,h,w),[]))
 cloud=[]
 for j,i in enumerate(q['train']):
  cams=[q['cameras'][e+'_'+str(i)]for e in ['left','right']]
  images=[cv2.imread(str(root/'dev'/(e+'_'+str(i)+'.png'))) for e in ['left','right']]
  xyz=np.load(root/'dev'/f'{i}.npz')['xyz']
  for n,points,res in tasks:res.append(sample(points,images,xyz,cams))
  y,x=np.where(np.any(xyz[::4,::4]!=0,axis=-1));y*=4;x*=4
  cloud.append(np.column_stack([xyz[y,x],images[0][2*y,2*x],np.full(len(x),i),x,y]).astype('f'))
 np.save(d/'cloud.npy',np.vstack(cloud))
 for n,points,res in tasks:
  data={}
  for j in range(0,len(points),64):
   r=reduce([(v[j:j+64],s[j:j+64],w[j:j+64])for v,s,w in res])
   for f,a in r.items():data.setdefault(f,[]).append(a)
  data={f:np.vstack(a)for f,a in data.items()};np.savez_compressed(d/(n+'.npz'),**data)
  m=data['counts']<2;rgb=complete(m,data['raw'],'harmonic')
  cv2.imwrite(str(d/(n+'.png')),rgb);print(root,n,'coverage',1-m.mean(),flush=True)
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(fit,case_dirs()))

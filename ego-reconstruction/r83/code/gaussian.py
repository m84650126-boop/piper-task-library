"""Anisotropic 3D Gaussian splatting. Optimize actual camera rasterizations against visible training rays."""
from common import *
import numpy as np,cv2,torch
from gsplat import rasterization
cv2.setNumThreads(2);torch.set_num_threads(2)
def gpu(x):return torch.as_tensor(np.ascontiguousarray(x),dtype=torch.float32,device='cuda')
def render(params,T,K,w,h,depth=False):
 means,quats,scales,opacity,rgb,angular=params
 direction=torch.nn.functional.normalize(T[:3,3]-means,dim=1)
 colors=(rgb+(angular*direction).sum(1,keepdim=True)).clamp(.001,.999)
 return rasterization(means,quats,scales,opacity,colors,torch.linalg.inv(T)[None],K[None],w,h,near_plane=.06,far_plane=12.,packed=False,eps2d=.16,render_mode='RGB+ED' if depth else 'RGB')[:2]
def seed(root,policy):
 al=read(root/'alignment.json');q=read(root/'split.json');mats=read(root/'surfaces.json')
 W,H=q['wh'];w,h=W//2,H//2;T=np.array(al['cameras'],'f');K=np.array([q['cameras']['left_'+str(i)]['K']for i in q['train']],'f');K[:,:2]*=.5
 masks=np.zeros((len(T),h,w),'uint8');init=[];quality=[];colors=[];dirs=[]
 for ix,(mat,a)in enumerate(mats.items()):
  tag='map'+str(ix);d=root/'cache';z=np.load(d/(tag+'.npz'));ok=z['support'];hh,ww=ok.shape
  p=grid(a,hh,ww);obs=p.copy();axis=layout(a)[-1];obs[:,:,axis]=al['planes'][ix]
  tex=cv2.resize(cv2.imread(str(d/(tag+'.png'))),(ww,hh),interpolation=cv2.INTER_AREA)
  valid=z['valid'];gain=z['gain'];median=z['median'];votes=z['votes']
  # Splat supervision only for verified visible pixels, no diffusion-filled region.
  for j in range(len(T)):
   sel=valid[j]&(np.abs(median.astype('f')-tex).mean(2)<32)
   if sel.sum()<64:continue
   u,_=project(obs[sel],T[j],K[j]);x,y=np.rint(u).astype(int).T
   m=(x>=0)&(x<w)&(y>=0)&(y<h)
   masks[j,y[m],x[m]]=1
  side=max(1,int(policy['stride']));yy,xx=np.indices(ok.shape)
  # Dense edge samples with a coarser lattice over smooth regions.
  grad=cv2.dilate(cv2.Canny(tex,48,108),np.ones((3,3),'uint8'))>0
  choose=ok&(((yy%side==0)&(xx%side==0))|(grad&(yy%2==1)&(xx%2==1)))
  delta=(a['box'][2]-a['box'][0])/ww
  quat=[[.70710678,0,.70710678,0],[.70710678,.70710678,0,0],[1.,0,0,0]][axis]
  sz=np.where(grad[choose],.63,.76)*side*delta
  N=len(sz);init.append(np.column_stack((p[choose],np.tile(quat,(N,1)),sz,sz*.91,sz*.15,tex[choose,::-1]/255.,np.full(N,ix))))
  print(root,tag,N,'centers')
 rays=[]
 for j,i in enumerate(q['train']):
  m=masks[j];m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),'uint8'))&m
  if m.sum()<1200:continue
  im=cv2.resize(cv2.imread(str(root/'dev'/f'left_{i}.png')),(w,h),interpolation=cv2.INTER_AREA)
  rays.append((gpu(T[j]),gpu(K[j]),gpu(im[:,:,::-1])/255.,gpu(m),int(i)))
 need(len(rays)>=3,'too few views to train 3DGS')
 return np.vstack(init).astype('f'),rays
def train(root,out,policy):
 raw,images=seed(root,policy);n=len(raw);need(n>=100,'low support')
 torch.manual_seed(83);rng=np.random.default_rng(83);x=gpu(raw);ref=x[:,:3];qu=x[:,3:7];r=x[:,7:10];c=x[:,10:13]
 # Long axes lie on the explicit surface. Constrain drift to sub-cell distances.
 def param(ch):return torch.nn.Parameter(torch.zeros((n,ch),device='cuda'))
 dx,dq,ds,o,col,sh=map(param,[3,4,3,1,3,3])
 optim=torch.optim.Adam([{'params':[v],'lr':rate}for v,rate in zip([dx,dq,ds,o,col,sh],[.024,.009,.018,.028,.042,.015])],fused=True)
 def state():return (ref+dx.tanh()*r[:,:1]*.33,torch.nn.functional.normalize(qu+.15*dq.tanh(),dim=1),r*(ds.tanh()*.42).exp(),torch.sigmoid(o[:,0]+1.55),c+.22*col.tanh(),.062*sh.tanh())
 def loss(item):
  t,k,im,m,i=item;h,w=m.shape;a,b=render(state(),t,k,w,h)
  alpha=b[0,:,:,0];pred=a[0]/b[0].clamp_min(.1)
  res=(pred-im).abs().mean(2);weighted=(res.clamp_max(.16)+.08*(1.-alpha))*m
  return weighted.sum()/m.sum().clamp_min(1)
 steps=policy['steps'];trace=[]
 with torch.no_grad():start=float(torch.stack([loss(v)for v in images]).mean())
 order=np.concatenate([rng.permutation(len(images))for _ in range(steps//len(images)+1)])
 for s,j in enumerate(order[:steps]):
  optim.zero_grad(set_to_none=True)
  l=loss(images[j])+.00055*(col.square().mean()+ds.square().mean()+dx.square().mean())
  l.backward();optim.step()
  if s%40==0 or s==steps-1:trace.append([s+1,float(l.detach())])
 with torch.no_grad():
  end=float(torch.stack([loss(v)for v in images]).mean());final=state()
  need(all(torch.isfinite(a).all()for a in final)and end<=start*1.02,'optimizer invalid')
  np.savez(out/'gaussians.npz',**dict(zip(['xyz','wxyz','sigma','opacity','rgb','angular'],[a.cpu().numpy()for a in final])),plane=raw[:,13].astype('int16'))
 save(out/'training.json',dict(engine='gsplat',device=torch.cuda.get_device_name(),count=n,steps=steps,views=[v[-1]for v in images],train_loss=[start,end],trace=trace,step_time_end=now(),mean_update_mm=float(torch.linalg.norm(final[0]-ref,dim=1).mean()*1000),valid_rays=int(sum(v[-2].sum()for v in images)),hash=sha(out/'gaussians.npz')))
 print(root,'train',len(images),n,start,end)
def load(path):
 z=np.load(path)
 return tuple(gpu(z[k])for k in ['xyz','wxyz','sigma','opacity','rgb','angular'])
if __name__=='__main__':
 for r in scenes():
  d=r/'smoke';d.mkdir(exist_ok=True);train(r,d,dict(steps=12,stride=3))

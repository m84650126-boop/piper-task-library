"""Static 3D Gaussian and PBR mesh compositor. Only rendered depth and coverage decide visibility."""
from common import *
import cv2,numpy as np
cv2.setNumThreads(2)
def visibility(raw,n):
 # Raw 16-bit emission buffer. Reject non-geometry, silhouettes and indirect emissions.
 idx=raw[:,:,2].astype('f')*32/65535;d=raw[:,:,1].astype('f')*5/65535
 valid=(abs(idx-idx.round())<.025)&(idx>.5)&(idx<n+.5)&(raw[:,:,0]<10)&(d>.06)
 return cv2.erode(valid.astype('uint8'),np.ones((5,5),'uint8'))>0,d
def mix(mesh,rgb,alpha,depth,region,Z,p):
 valid=region&(alpha>.53)&(abs(Z-depth)<(.005+Z*.009)*p['depth_factor'])&np.isfinite(depth)
 soft=np.minimum(cv2.distanceTransform(valid.astype('uint8'),1,3)*.18,1.)
 f=(soft*np.clip((alpha-.53)/.4,0,1)*p['blend'])[:,:,None]
 # Recover fine detail of the high density texture without adding the same edge twice.
 m=mesh.astype('f');g=np.clip(rgb,0,255).astype('f')
 adjusted=g+(m-cv2.GaussianBlur(m,(0,0),2.0))*.78-(g-cv2.GaussianBlur(g,(0,0),2.0))*.55
 final=np.rint(m+(adjusted-m)*f).clip(0,255).astype('uint8')
 need(np.array_equal(final[~region],mesh[~region]),'foreground overwrite')
 return final,f[:,:,0]
def compose(root,d,cam,name,state,p):
 from gaussian import gpu,render
 import torch
 mesh=cv2.imread(str(d/(name+'_mesh.png')));h,w=mesh.shape[:2]
 raw=cv2.imread(str(root/'comparison'/(name+'_mask.png')),-1)
 region,Z=visibility(raw,len(read(root/'surfaces.json')))
 with torch.no_grad():
  rgbd,alpha=render(state,gpu(cam['T']),gpu(cam['K']),w,h,True)
  rgbd=rgbd[0].cpu().numpy();alpha=alpha[0,:,:,0].cpu().numpy()
 need(np.isfinite(rgbd).all() and np.isfinite(alpha).all(),'bad splat')
 color=rgbd[:,:,2::-1]*255/np.maximum(.02,alpha[:,:,None])
 final,f=mix(mesh,color,alpha,rgbd[:,:,3],region,Z,p)
 cv2.imwrite(str(d/(name+'.png')),final,[16,2]);cv2.imwrite(str(d/(name+'_weight.png')),np.uint8(f*255))
 if (f>0).any():delta=float(cv2.absdiff(mesh,final).mean(2)[f>0].mean())
 else:delta=0.
 return dict(frame=cam['frame'],eligible=float(region.mean()),splat_fraction=float((f>0).mean()),mean_weight=float(f.mean()),mean_effect=delta,moving_pixels_edited=int(np.count_nonzero((raw[:,:,0]>32760)&np.any(mesh!=final,2))))
def frame_metrics(a,b,valid):
 # Mask derived from frozen mesh, not ground truth. Strong reference edges measured in common frame.
 g,h=[cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('f')for im in [a,b]];err=cv2.absdiff(a,b).mean(2)
 HH,WW=g.shape;edge=np.ones(g.shape,bool);edge[int(.18*HH):int(.82*HH),int(.18*WW):int(.82*WW)]=False
 def high(x):return x-cv2.GaussianBlur(x,(0,0),1.55)
 def ms(x,y):
  blur=lambda v:cv2.GaussianBlur(v,(11,11),1.5)
  u,v=blur(x),blur(y)
  return float(np.mean((2*u*v+6.5025)*(2*(blur(x*y)-u*v)+58.5225)/((u*u+v*v+6.5025)*(blur(x*x)-u*u+blur(y*y)-v*v+58.5225))))
 def edges(x):return cv2.Canny(cv2.GaussianBlur(x.astype('uint8'),(3,3),.7),30,76)>0
 x,y=edges(g),edges(h)
 def recall(x,y,m):return ((x&m)&(cv2.dilate(y.astype('uint8'),np.ones((7,7),'uint8'))>0)).sum()/max(1,(x&m).sum())
 def quality(m):
  r=recall(x,y,m);p=recall(y,x,m)
  return float(2*p*r/max(1.e-6,p+r))
 g1,h1=map(cv2.pyrDown,[g,h])
 d=np.abs(high(g)-high(h));allpix=np.ones(g.shape,bool)
 return dict(mae=float(err.mean()),border=float(err[edge].mean()),ssim=(ms(g,h)+ms(g1,h1))*.5,hf_mae=float(d.mean()),edge_f1=quality(allpix),projected_edge_f1=quality(valid)if valid.sum()>5000 else None,projected_mae=float(err[valid].mean())if valid.sum()>5000 else None)
def scores(root,d,name,ref):
 prev=root/'comparison';mask=visibility(cv2.imread(str(prev/(name+'_mask.png')),-1),len(read(root/'surfaces.json')))[0]
 x={}
 for key,fn in [('anchor',prev/(name+'.png')),('mesh',d/(name+'_mesh.png')),('hybrid',d/(name+'.png'))]:
  x[key]=frame_metrics(ref,cv2.imread(str(fn)),mask)
 return x
def summary(measures):
 ret={}
 for key in measures[0]:
  avg={}
  for metric in measures[0][key]:
   vals=[q[key][metric] for q in measures if q[key][metric]!=None]
   avg[metric]=float(np.mean(vals))if vals else None
  avg['worst']=max(q[key]['mae']for q in measures)
  avg['objective']=.35*avg['mae']+.20*avg['worst']+.15*avg['border']+.10*avg['hf_mae']+10*(1-avg['ssim'])+10*(1-avg['edge_f1'])
  ret[key]=avg
 return ret

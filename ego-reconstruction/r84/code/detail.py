"""Supplemental repair. A second, independent, finite set of world-space radiance samples anchored to observed depths."""
from predict import *
def build(r,d):
 q=guard(r);T,K=poses(r,q);T=T.astype('f');K=K.astype('f')
 valid=np.load(r/'observations.npz')['valid']
 W,H=q['wh'];w=576;h=round(H*w/W);K[:2]*=np.array([[w/W],[h/H]])
 ys,xs=np.indices((h,w));rays=np.stack([xs,ys,np.ones_like(xs)],2)@np.linalg.inv(K).T
 colors=np.stack([cv2.resize(cv2.imread(str(r/'dev'/f'left_{i}.png')),(w,h),interpolation=3)for i in q['train']])
 world=read(r/'anchor/world.json')if q['registered']else None
 rows=[];n_direct=0;stats=[]
 for j,i in enumerate(q['train']):
  model=np.load(r/'points'/f'{i}.npy')
  z=((model-T[j,:3,3])@T[j,:3,2]).astype('f');ok=valid[j]&(z>.11)
  if ok.sum()<30:continue
  # Interpolate only near supported surfaces. Uncertain samples stay in the visual representation.
  dist,l=cv2.distanceTransformWithLabels((~ok).astype('uint8'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
  lookup=np.zeros(l.max()+1,'f');lookup[l[ok]]=z[ok]
  depth=cv2.resize(cv2.medianBlur(lookup[l],5),(w,h));distance=cv2.resize(dist,(w,h))
  p=(rays*depth[...,None])@T[j,:3,:3].T+T[j,:3,3];p=p.astype('f')
  keep=(distance<.11*min(z.shape))&(depth>.13)&(depth<7.)
  if world:keep&=~support_mask(world,p)
  # Require color agreement in multiple separated training views. No held-out appearance used.
  votes=np.zeros((h,w),'uint8');count=np.zeros_like(votes)
  for m in neighbors(T,j,11):
   uv,zz=project(p,T[m],K);other=cv2.remap(colors[m],uv,None,cv2.INTER_LINEAR)
   field=(zz>.12)&(uv[:,:,0]>0)&(uv[:,:,0]<w-1)&(uv[:,:,1]>0)&(uv[:,:,1]<h-1)
   err=cv2.blur(cv2.absdiff(other,colors[j]),(3,3)).mean(2)
   votes+=field&(err<26);count+=field
  keep&=(votes>=2)&(votes>=count*.37)
  n_direct+=int((keep&(distance<1.5)).sum())
  # Color, not geometry, is allowed to depend on viewing direction. A fixed Gaussian field is exported.
  rows.append(np.column_stack([p[keep],colors[j][keep,::-1].astype('f')/255,depth[keep]/K[0,0],(votes[keep]/np.maximum(1,count[keep]))*np.exp(-distance[keep]/18),np.full(keep.sum(),j)]).astype('f'))
  stats.append(int(keep.sum()))
 need(len(rows)>0,'no detail evidence')
 obs=np.vstack(rows)
 np.savez(d/'details.npz',samples=obs,poses=T)
 save(d/'support.json',dict(sample_count=len(obs),per_view=stats,near_measurement=n_direct,sha=sha(d/'details.npz'),decision='visual only',time=now()))
 print('detail',r,len(obs),flush=True)
def render(r,d,q,st,k,old,source):
 cam=q['cameras'][k];t=np.array(cam['T']);w,h=q['wh']
 data,poses=source
 angle=np.maximum(0,1-poses[:,:3,2]@t[:3,2])
 dist=np.linalg.norm(poses[:,:3,3]-t[:3,3],axis=1)
 rank=np.sqrt(2*angle)+dist/.85
 subset=np.argsort(rank)[:5];choose=np.isin(data[:,8],subset)
 val=gpu(data[choose]);x=val[:,:3].contiguous();N=len(x)
 if not N:return old,0.
 # Estimate depth and color separately by observation cluster. Resolve foreground outliers via robust consensus.
 T=gpu(t);K=gpu(cam['K']);clouds=[];weights=[]
 for idx in subset:
  cut=val[:,8]==float(idx);b=val[cut];n=len(b)
  if not n:continue
  quat=torch.zeros((n,4),device='cuda');quat[:,0]=1
  s=b[:,6:7].expand(-1,3)*.81
  rgb,alpha=rasterization(b[:,:3].contiguous(),quat,s.contiguous(),(.52+.43*b[:,7]).contiguous(),b[:,3:6].contiguous(),torch.linalg.inv(T)[None],K[None],w,h,near_plane=.08,far_plane=10.,packed=True,eps2d=.24)[:2]
  clouds.append(rgb[0]/alpha[0].clamp_min(.05))
  weights.append(alpha[0]*float(np.exp(-(rank[idx]-rank[subset[0]])/(.03+rank[subset[0]]*.7))))
 if len(clouds)<2:return old,0.
 colors=torch.stack(clouds);a=torch.stack(weights)
 mean=(colors*a).sum(0)/a.sum(0).clamp_min(.01)
 resid=(colors-mean).abs().mean(3,keepdim=True)
 aw=a/(1+(resid/.09)**2)
 sharp=(colors*aw).sum(0)/aw.sum(0).clamp_min(.01)
 alpha=(aw.sum(0)*.80).clamp(0,.91)*((a>.04).sum(0)>=2)
 if q['registered']:
  raw=cv2.imread(str(r/'comparison'/(k+'_mask.png')),-1)
  alpha*=gpu(cv2.dilate((raw[:,:,0]>32760).astype('uint8'),np.ones((7,7),'uint8'))==0)[...,None]
 image=u8((gpu(old)*(1-alpha)+255*sharp[:,:,[2,1,0]]*alpha).cpu().numpy())
 return image,float((alpha>.1).float().mean())

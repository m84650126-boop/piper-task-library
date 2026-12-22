"""Joint geometry-constrained Gaussian fitting and differentiable inverse shading in linear RGB."""
from space import *
from gsplat import rasterization
def shade(x,n,a,s,r,env,key,view):
 direction=fn.normalize(view[:3,3]-x,dim=-1)
 nx,ny,nz=n.unbind(1);basis=torch.stack((nx,ny,nz,nx*ny,ny*nz,nx*nz,nx*nx-ny*ny,3*nz*nz-1),1)
 # Fix the ambient gauge. Leave large-scale irradiance, one broad specular lobe and exposure variable.
 irradiance=(basis@env).clamp(-.68,.68).exp()
 l=fn.normalize(key[:3],dim=0);h=fn.normalize(direction+l,dim=1)
 cos=(n*h).sum(1,keepdim=True).clamp(.001,1)
 facing=(n*l).sum(1,keepdim=True).clamp(.0,1.)
 gloss=s*key[3:].exp().clamp(.3,2.)*facing*cos.pow(2/r.square().clamp_min(.04))
 return (a*irradiance+gloss).clamp(.00001,1).pow(1/2.2)
def forward(state,T,K,w,h,depth=False,flat=False,light=None):
 x,n,qu,scale,opacity,a,s,r,env,key=state
 col=a.clamp_min(.00001).pow(1/2.2)if flat else shade(x,n,a,s,r,env,key if light is None else light,T)
 return rasterization(x,qu,scale,opacity,col.contiguous(),torch.linalg.inv(T)[None],K[None],w,h,near_plane=.06,far_plane=12.,packed=True,eps2d=.21,render_mode='RGB+ED'if depth else 'RGB')[:2]
fields=['xyz','normal','wxyz','sigma','opacity','albedo','specular','roughness','irradiance','key']
def load_state(d):
 g=np.load(d/'radiance.npz')
 return tuple(gpu(g[k])for k in fields)
def fit(root,d,policy):
 q=guard(root);T,K=poses(root,q);g=np.load(d/'geometry.npz');x0=gpu(g['xyz']);c0=gpu(g['colors']).clamp(.012,.985);n0=gpu(g['normal'])
 normal=fn.normalize(n0,dim=1);N=len(x0)
 prior=gpu(g['radius'])[:,None]
 mask=np.load(root/'observations.npz')['valid']
 W,H=q['wh'];w=736;h=int(round(H*w/W));K[:2]*=np.array([[w/W],[h/H]])
 items=[]
 for j,i in enumerate(q['train']):
  im=cv2.resize(cv2.imread(str(root/'dev'/f'left_{i}.png')),(w,h),interpolation=3)
  support=cv2.resize(mask[j].astype('uint8'),(w,h),interpolation=0)
  if support.sum()<220:continue
  items.append((gpu(im[:,:,::-1])/255.,gpu(support),gpu(T[j]),int(i)))
 need(len(items)>=2,'not enough supervised views')
 K=gpu(K);rng=np.random.default_rng(84);torch.manual_seed(84)
 normals=normal.detach().cpu().numpy()
 aux=np.zeros_like(normals);aux[:,0]=1.;aux[np.abs(normals[:,0])>.85]=[0,1,0]
 tangent=unit(np.cross(aux,normals));rot=np.stack([tangent,np.cross(normals,tangent),normals],2)
 bad=np.linalg.det(rot)<.8;rot[bad]=np.eye(3)
 quat=gpu(Rotation.from_matrix(rot).as_quat()[:,[3,0,1,2]])
 par=lambda h,w:torch.nn.Parameter(torch.zeros((h,w),device='cuda'))
 dx,dq,scale,op,alb,spec,rough=[par(N,k)for k in [3,4,3,1,3,1,1]]
 env=par(8,3);key=torch.nn.Parameter(gpu([.2,-.4,.86,0.,0.,0.]));gain=par(len(items),3)
 opt=torch.optim.Adam([dict(params=[val],lr=lr)for val,lr in zip([dx,dq,scale,op,alb,spec,rough,env,key,gain],[.022,.015,.018,.032,.064,.038,.044,.003,.007,.01])],fused=True)
 def state():
  xyz=x0+prior*dx.tanh()*.48;qu=fn.normalize(quat+.10*dq.tanh(),dim=1)
  size=prior*gpu([1.,.92,.37])*policy['scale']*(scale.tanh()*.54).exp()
  a=((c0+.26*alb.tanh()).clamp(.006,1))**2.2
  return xyz,normal,qu,size,torch.sigmoid(op[:,0]+1.3),a,torch.sigmoid(spec-1.9)*.17,.22+.66*rough.sigmoid(),env,key
 def loss(i):
  im,valid,t,_=items[i];img,alpha=forward(state(),t,K,w,h)
  color=(img[0]/alpha[0].clamp_min(.12))*((gain[i]-gain.mean(0))*.14).clamp(-.15,.15).exp()
  residual=(im-color).abs().mean(-1)
  base=(residual.clamp_max(policy['trim'])+.09*(1-alpha[0,:,:,0]))*valid
  edges=(color[:,1:]-color[:,:-1]-(im[:,1:]-im[:,:-1])).abs().mean(-1).clamp_max(.16)
  return (base.sum()+policy['edge']*(edges*valid[:,1:]*valid[:,:-1]).sum())/valid.sum().clamp_min(1)
 seq=np.concatenate([rng.permutation(len(items))for _ in range(1+policy['steps']//len(items))])
 trace=[]
 with torch.no_grad():before=float(torch.stack([loss(i)for i in range(len(items))]).mean())
 for step,j in enumerate(seq[:policy['steps']]):
  opt.zero_grad(set_to_none=True)
  l=loss(j)+.0007*(dx.square().mean()+scale.square().mean()+alb.square().mean())+policy['reg']*(env.square().mean()+.045*rough.square().mean()+.02*spec.square().mean())+.00021*gain.square().mean()
  l.backward();torch.nn.utils.clip_grad_norm_([env,key],.06);opt.step()
  if step%45==0:trace.append(float(l.detach()))
 with torch.no_grad():
  after=float(torch.stack([loss(i)for i in range(len(items))]).mean());params=[v.detach().cpu().numpy()for v in state()]
 need(all(np.isfinite(a).all()for a in params),'nonfinite model')
 np.savez(d/'radiance.npz',**dict(zip(fields,params)))
 ply(d/'space.ply',params[0],params[5]**(1/2.2),g['faces'])
 stats=dict(train=[before,after],trace=trace,steps=policy['steps'],views=[z[-1]for z in items],count=N,mean_move_mm=float(np.mean(np.linalg.norm(params[0]-g['xyz'],axis=1))*1000),environment=params[-2].tolist(),key=params[-1].tolist(),exposure=gain.detach().cpu().numpy().tolist(),roughness_p10_p50_p90=np.percentile(params[7],[10,50,90]).tolist(),specular_p10_p50_p90=np.percentile(params[6],[10,50,90]).tolist(),hash=sha(d/'radiance.npz'),mesh=sha(d/'space.ply'))
 save(d/'lighting.json',stats);print('fitted',d,N,len(items),before,after,flush=True)

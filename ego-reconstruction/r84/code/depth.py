"""Full frustum calibrated plane sweep with multi-view robust photometric consistency."""
from partition import *
import torch,torch.nn.functional as fn
torch.set_num_threads(3);cv2.setNumThreads(2)
def gpu(x):return torch.as_tensor(np.ascontiguousarray(x),device='cuda',dtype=torch.float32)
def poses(root,q):
 T=np.array([q['cameras']['left_'+str(i)]['T']for i in q['train']])
 if q['registered']:T=np.array(read(root/'alignment.json')['cameras'])
 K=np.array(q['cameras']['left_'+str(q['train'][0])]['K'])
 return T,K
def neighbors(T,j,limit=5):
 # Prefer short baselines with overlap. No depth interval, manual boxes or temporal crop per recording.
 delta=np.linalg.norm(T[:,:3,3]-T[j,:3,3],axis=1)
 angle=1-T[:,:3,2]@T[j,:3,2]
 value=np.abs(np.log((delta+.002)/.095))+4*angle+.035*np.abs(np.arange(len(T))-j)
 return [int(i)for i in np.argsort(value)if i!=j and angle[i]<.8][:limit]
def sweep(j,T,K,images,ray):
 ix=neighbors(T,j,4);h,w=ray.shape[:2]
 if len(ix)<2:return np.zeros((h,w,3),'f')
 A=np.linalg.inv(T[ix])@T[j];M=gpu(K@A[:,:3,:3]);o=gpu((K@A[:,:3,3,None])[:,:,0])
 uv=torch.einsum('kij,hwj->khwi',M,ray)
 r=images[j:j+1];b=images[ix];N=len(ix)
 pool=lambda m:fn.avg_pool2d(m,5,1,2)
 ar=pool(r);var=(pool(r*r)-ar*ar).clamp_min(0)
 scores=[];steps=96
 inv=torch.linspace(1/6.,1/.22,steps,device='cuda')
 for group in inv.split(16):
  p=uv[:,None]+o[:,None,None,None,:]*group[None,:,None,None,None]
  xy=p[...,:2]/p[...,2:].clamp_min(.001)
  xy=xy*gpu([2/(w-1),2/(h-1)])-1
  valid=(xy.abs().amax(-1)<.985)&(p[...,2]>.05)
  u=fn.grid_sample(b,xy.reshape(N,-1,w,2),align_corners=True).view(N,-1,h,w)
  mu=pool(u);vv=(pool(u*u)-mu*mu).clamp_min(0)
  corr=(pool(r*u)-ar*mu)/torch.sqrt((var+3.2)*(vv+3.2))
  score=(1-corr)*.72+(pool((u-r).abs())/48).clamp_max(1.5)*.28
  # Best two or three independent observations must support each point.
  scores.append(torch.topk(torch.where(valid,score,3.),min(3,N),dim=0,largest=False).values[:max(2,min(3,N-1))].mean(0))
 cost=torch.cat(scores);best,k=cost.min(0)
 prev=cost.gather(0,(k-1).clamp_min(0)[None])[0];nxt=cost.gather(0,(k+1).clamp_max(steps-1)[None])[0]
 shift=(.5*(prev-nxt)/(prev+nxt-2*best).clamp_min(.0001)).clamp(-.5,.5)
 z=1/(inv[k]+shift*(inv[1]-inv[0]))
 ok=(best<.54)&(k>0)&(k<steps-1)&(var[0,0]>6)
 pts=((ray*z[...,None])@gpu(T[j,:3,:3].T)+gpu(T[j,:3,3]))
 return (pts*ok[...,None]).cpu().numpy()
def depth(root):
 q=guard(root);T,K=poses(root,q);out=root/'points';out.mkdir(exist_ok=True)
 if q['registered']:
  for j,i in enumerate(q['train']):
   raw=np.array(q['cameras'][f'left_{i}']['T']);m=T[j]@np.linalg.inv(raw)
   p=np.load(root/'dev'/f'{i}.npz')['xyz'][::2,::2]
   xyz=np.where((p!=0).any(2,keepdims=True),p@m[:3,:3].T+m[:3,3],0)
   np.save(out/f'{i}.npy',xyz.astype('f'))
 else:
  W,H=q['wh'];w=400;h=int(round(H*w/W))
  imgs=np.stack([cv2.resize(cv2.imread(str(root/'dev'/f'left_{i}.png'),0),(w,h),interpolation=3)for i in q['train']])
  images=gpu(imgs)[:,None];K[:2]*=np.array([[w/W],[h/H]])
  y,x=np.indices((h,w));ray=gpu(np.stack([x,y,np.ones_like(y)],2)@np.linalg.inv(K).T)
  for j,i in enumerate(q['train']):
   xyz=sweep(j,T,K,images,ray);np.save(out/f'{i}.npy',xyz)
 print('depth',root,now(),flush=True)
if __name__=='__main__':
 for root in scenes():
  if read(root/'split.json')['registered']==(sys.argv[1]=='reference'):depth(root)

"""Input adapter. No asset identity or other sample semantics enter the reconstruction routines."""
from common82 import *
import cv2,numpy as np,shutil
from scipy.spatial.transform import Rotation
cv2.setNumThreads(4)
def prepare(root,conf):
 d=root/'seed';d.mkdir(exist_ok=False,parents=True)
 base=P(conf['base']).resolve();k=base.name
 reg=read(base/'registration.json');cal=read(base/'evidence'/(k+'_cal.json'));n=cal['N']
 s=read(base/'selection.json');v=s['active'];src=base/'results'/v
 need(sha(base/'input'/(k+'.mcap'))==reg['raw']==cal['source']['sha256'],'video mismatch')
 for m,file in [('mesh','scene.blend'),('world','world.json'),('registration','registration.json'),('recipe','recipe.json')]:
  need(s['binding'][m]==sha(src/file),'seed mismatch');shutil.copyfile(src/file,d/file)
 for f in ['state.json','physics.usdc','traces.npz','selection.json']:shutil.copyfile(base/f,d/f)
 need(sha(d/'state.json')==s['state']and read(d/'state.json')['world']==sha(d/'world.json'),'dynamic binding')
 train=sorted(set(reg['train']));original=train+cal['reserved'];groups=split(n,original)
 new=set(sum(groups,[]));denied=new|set(cal['reserved'])
 poses=[cameras(cal,reg,i,'left')for i in range(n)]
 need(all(len(set(cal['T'][a][i][0]for a in ['left','right']))==1 for i in range(n)),'sync')
 train=sorted(set(train)|{int(i)for i in np.linspace(0,n-1,31).round()if min(abs(i-z)for z in denied)>2})
 need(not set(train)&denied,'leak')
 tokens={f'{eye}_{i}':cameras(cal,reg,i,eye)for i in train+sorted(new)for eye in ['left','right']}
 for i in reg['train']:need(np.allclose(tokens[f'left_{i}']['T'],reg['cameras'][f'left_{i}']['T']),'camera drift')
 dev=sorted(set(read(src/'recipe.json')['views'])|{train[0],train[len(train)//3],train[-1]})
 for i in dev:
  for f in (base/'evidence/instances').glob(f'{i}_*.png'):
   a=d/'masks'/str(i);a.mkdir(exist_ok=True,parents=True);shutil.copyfile(f,a/f.name)
 for m,a in reg['atlases'].items():
  t=d/a['file'];t.parent.mkdir(exist_ok=True,parents=True)
  need(sha(base/a['file'])==a['sha256'],'texture mismatch')
  shutil.copyfile(base/a['file'],t)
  shutil.copyfile(base/'evidence'/(m+'_support.npz'),d/(m+'.npz'))
 paths={eye:str(base/'cache'/k/(eye+'.h264'))for eye in ['left','right']}
 protocol=dict(n=n,train=train,dev=dev,history=original,groups=groups,wh=cal['wh'],cameras=tokens,source=reg['raw'],streams={k:sha(f)for k,f in paths.items()},protocol=sha('code/protocol.json'),seed=s['binding'])
 save(root/'split.json',protocol);save(root/'private.json',paths)
 print(root,n,groups,train,dev,flush=True)
def disparity(c1,c2,ims,sz):
 K=np.array(c1['K']);J=np.array(c2['K']);u=np.array(c1['T']);v=np.array(c2['T']);rot=v[:3,:3].T
 factor=.75
 a,b=[int(i*factor)for i in sz];K[:2]*=factor;J[:2]*=factor
 l,r,L,R,W,*_=cv2.stereoRectify(K,None,J,None,(a,b),rot@u[:3,:3],rot@(u[:3,3]-v[:3,3]),flags=cv2.CALIB_ZERO_DISPARITY,alpha=0)
 def warp(k,h,p,im):
  m=cv2.initUndistortRectifyMap(k,None,h,p[:,:3],(a,b),cv2.CV_32FC2)[0]
  return cv2.remap(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),m/factor,None,cv2.INTER_LINEAR),m
 A,x=warp(K,l,L,ims[0]);B,_=warp(J,r,R,ims[1])
 def calc(a,b):return cv2.StereoSGBM_create(0,176,5,8*25,32*25,1,31,8,60,2,cv2.STEREO_SGBM_MODE_SGBM_3WAY).compute(a,b)/16.
 dd=calc(A,B);db=calc(B[:,::-1],A[:,::-1])[:,::-1]
 yy,xx=np.indices(dd.shape);xr=np.rint(xx-dd).astype(int).clip(0,a-1)
 good=(abs(dd-db[yy,xr])<1.2)&(dd>12)&(dd<174)&(xr>0)
 xyz=cv2.reprojectImageTo3D(dd.astype('f'),W)[good]@l@u[:3,:3].T+u[:3,3]
 px=np.rint(x[good]/(factor*2)).astype(int);grid=np.zeros((sz[1]//2,sz[0]//2,3),'f')
 ok=(px[:,0]>=0)&(px[:,0]<grid.shape[1])&(px[:,1]>=0)&(px[:,1]<grid.shape[0])
 grid[px[ok,1],px[ok,0]]=xyz[ok]
 return grid
def develop(root):
 q=read(root/'split.json');cache=root/'dev';cache.mkdir(exist_ok=True)
 v=[cv2.VideoCapture(f) for f in read(root/'private.json').values()]
 h={}
 for i in range(q['n']):
  for s in v:need(s.grab(),'decode failure')
  if i not in q['train']:continue
  ims=[s.retrieve()[1]for s in v]
  dst=cache/f'{i}.npz'
  xyz=disparity(*[q['cameras'][e+'_'+str(i)]for e in ['left','right']],ims,q['wh'])
  np.savez_compressed(dst,xyz=xyz)
  h[dst.name]=sha(dst)
  for eye,im in zip(['left','right'],ims):
   f=cache/(eye+'_'+str(i)+'.png');cv2.imwrite(str(f),im,[16,1]);h[f.name]=sha(f)
 save(root/'training.json',h);print(root,'training',len(h),flush=True)
if __name__=='__main__':
 cfg=read('cases.json')
 for root in case_dirs():prepare(root,cfg[root.name])
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(develop,case_dirs()))

from stereo import *
from math import pi,cos,sin
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
def R(a=0,axis='z'):return Rotation.from_euler(axis,a).as_matrix()
def normalize(x):return np.array(x)/np.linalg.norm(x)
def pose(p=(0,0,0),a=0):return dict(xyz=p,R=R(a) if np.ndim(a)==0 else a)
def loadcase(k,origin=(0,0,0),basis=np.eye(3)):
 global key,q,N,O,B
 key=k;q=read(E/(k+'_cal.json'));N=q['N'];O=np.asarray(origin);B=np.asarray(basis)
def camera(i,side='left'):
 K,Q,t=cam(q,i,side);return K,B.T@Q,B.T@(t-O)
def project(i,x,side='left'):
 K,Q,t=camera(i,side);p=(np.asarray(x)-t)@Q@K.T;return p[...,:2]/p[...,2:]/2
def plane(i,uv,z=0,d=2,side='left'):
 K,Q,t=camera(i,side);v=np.c_[np.array(uv)*2,np.ones(len(uv))]@np.linalg.inv(K).T@Q.T
 return t+v*((z-t[d])/v[:,d:d+1])
def stereo(i,uv):
 M=[]
 for s in ['left','right']:
  K,Q,t=camera(i,s);M.append(K@np.c_[Q.T,-Q.T@t])
 p=np.array(uv,float)*2
 x=cv2.triangulatePoints(*M,p[:,:2].T,p[:,2:].T);return (x[:3]/x[3]).T
def at(i,*xy):
 grid=np.load(E/f'{key}_{i}.npz')['xyz'];out=[]
 for x,y in xy:
  w=grid[max(y-7,0):y+8,max(x-7,0):x+8];a=w[np.linalg.norm(w,axis=2)>0];out.append((np.median(a,axis=0)-O)@B if len(a) else [np.nan]*3)
 return np.array(out)
def scene(k,stage,o,b):
 loadcase(k,o,b);global D,plan
 D=A/'results'/k/stage;(D/'textures').mkdir(parents=True,exist_ok=True)
 plan=dict(case=k,stage=stage,axes=[O,B],bodies={},poses=dict(start={},end={}),views={},lights=[],ambient=[.16,.16,.16],fill=.53,shapes=[],collision=[])
 for state,idx in [('start',[0,3,6]),('end',[N-1,N-4,N-7])]:
  for ix,i in enumerate(idx):
   for side in ['left','right']:
    K,Q,t=camera(i,side);T=np.eye(4);T[:3,:3]=Q;T[:3,3]=t
    plan['views'][f'{state}_{ix}_{side}']=dict(pose=state,index=i,T=T,K=K)
 return plan
def body(n,dim,m,p,s=None,com=[0,0,0],**kw):
 plan['bodies'][n]=dict(dim=dim,mass=m,com=com,**kw)
 plan['poses']['start'][n]=p;plan['poses']['end'][n]=s or p
def hit(n,p,d,a=0):
 plan['collision'].append(dict(root=n,size=d,kind=['','sphere','cylinder','box'][len(d)],**pose(p,a)))
def add(n,p,d,c,tex='',rough=.55,b=.0015,a=0,base='Room',coll=False,face='all',kind='box',**kw):
 if coll:hit(base,p,d,a)
 plan['shapes'].append(dict(name=n,size=d,color=c,skin=tex,rough=rough,bevel=b,root=base,kind=kind,face=face,**pose(p,a),**kw))
def light(pos,size,power,target=(0,0,0),rgb=(1,.98,.94)):plan['lights'].append([pos,size,power,rgb,target])
def texture(n,x):
 assert cv2.imwrite(str(D/'textures'/(n+'.png')),np.uint8(np.clip(x,0,255)),[16,3])
def noise(n,c,steps,w=512,h=512):
 rng=np.random.default_rng(685);out=np.ones((h,w,3))*list(bytes.fromhex(c))[::-1]
 for x,y,sd in steps:out+=cv2.resize(rng.normal(0,sd,(y,x)),(w,h),interpolation=cv2.INTER_CUBIC)[:,:,None]
 texture(n,out);return out
def warp(n,i,uv,w,h,exclude=[],blur=0,side='left'):
 src=img(key,q,i,side);m=cv2.getPerspectiveTransform(np.float32(uv)*2,np.float32([[0,0],[w,0],[w,h],[0,h]]));x=cv2.warpPerspective(src,m,(w,h),borderMode=cv2.BORDER_REFLECT)
 if exclude:
  mask=np.zeros(src.shape[:2],'uint8')
  for a in exclude:cv2.fillPoly(mask,[np.int32(a)*2],255)
  mask=cv2.warpPerspective(mask,m,(w,h));x=cv2.inpaint(x,mask,5,cv2.INPAINT_TELEA)
 if blur:x=cv2.GaussianBlur(x,(0,0),blur)
 texture(n,x);return x
def done():save(D/'spec.json',plan)

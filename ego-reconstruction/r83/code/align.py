"""Robust joint multi-view pose and support-plane adjustment. No optimization of test poses."""
from common import *
import numpy as np,cv2
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial.transform import Rotation
cv2.setNumThreads(2)
def solve(root):
 q=read(root/'split.json');need(sha(root/'split.json')==read('locked.json')[root.name],'not locked')
 atl=list(read(root/'surfaces.json').values());frames=q['train'];n=len(frames);m=len(atl)
 mats=[q['cameras']['left_'+str(i)]for i in frames];K=np.array([x['K']for x in mats]);T=np.array([x['T']for x in mats])
 features=[];samples=[];sift=cv2.SIFT_create(nfeatures=4200,contrastThreshold=.025)
 for j,i in enumerate(frames):
  im=cv2.imread(str(root/'dev'/f'left_{i}.png'),0);xyz=np.load(root/'dev'/f'{i}.npz')['xyz']
  ids=np.zeros(xyz.shape[:2],'uint8')
  for a,d in enumerate(atl):
   x,y,z=layout(d);l,b,r,t=d['box']
   ok=(abs(xyz[:,:,z]-d['depth'])<.023)&(xyz[:,:,x]>l)&(xyz[:,:,x]<r)&(xyz[:,:,y]>b)&(xyz[:,:,y]<t)&np.any(xyz!=0,2)
   ids[ok]=a+1
   if ok.sum()>400:samples.append((a,j,np.median(xyz[ok][::13],axis=0)))
  mask=cv2.resize(cv2.dilate((ids>0).astype('uint8'),np.ones((4,4),'uint8')),im.shape[::-1],interpolation=0)
  pts,h=sift.detectAndCompute(im,mask)
  if h is None:features.append(None);continue
  uv=np.array([p.pt for p in pts]);xi,yi=(uv/2).astype(int).T
  cat=cv2.dilate(ids,np.ones((4,4),'uint8'))[yi,xi]-1
  features.append((uv,h,cat))
 pair=[];matcher=cv2.BFMatcher()
 for j in range(n):
  if features[j] is None:continue
  u,desc,c=features[j]
  for l in [j+1,j+3,j+7]:
   if l>=n or features[l]is None:continue
   v,tar,ct=features[l];valid=[p for row in matcher.knnMatch(desc,tar,k=2)if len(row)==2 for p,s in [row]if p.distance<.73*s.distance and c[p.queryIdx]==ct[p.trainIdx] and c[p.queryIdx]<m]
   for p in sorted(valid,key=lambda p:p.distance)[:220]:pair.append((j,l,c[p.queryIdx],*u[p.queryIdx],*v[p.trainIdx]))
 raw=np.array(pair).reshape(-1,7);base=np.array([a['depth']for a in atl]);axes=np.array([layout(a)[2]for a in atl]);ns=np.eye(3)[axes]
 def poses(w):
  X=T.copy();d=w[:6*n].reshape(n,6)
  X[:,:3,3]+=d[:,:3]*.002;X[:,:3,:3]=Rotation.from_rotvec(d[:,3:]*.002).as_matrix()@T[:,:3,:3]
  return X,base+w[6*n:]*.004
 def errors(w,rows):
  a,b,idx=rows[:,:3].astype(int).T;X,H=poses(w)
  ray=np.einsum('ijk,ik->ij',X[a,:3,:3],np.c_[(rows[:,3:5]-K[a,:2,2])/K[a,0,0,None],np.ones(len(a))])
  z=(H[idx]-np.sum(ns[idx]*X[a,:3,3],1))/(np.sum(ns[idx]*ray,1)+1e-10)
  p=X[a,:3,3]+z[:,None]*ray;d=np.einsum('ijk,ij->ik',X[b,:3,:3],p-X[b,:3,3])
  return d[:,:2]/np.maximum(d[:,2:],.01)*K[b,0,0,None]+K[b,:2,2]-rows[:,5:]
 w=np.zeros(6*n+m);raw=raw[np.linalg.norm(errors(w,raw),axis=1)<18]
 val=raw[::5];fit=np.delete(raw,np.arange(0,len(raw),5),axis=0)
 def fun(w):
  X,H=poses(w)
  depth=[((X[j,:3,:3]@T[j,:3,:3].T@(p-T[j,:3,3])+X[j,:3,3])[axes[a]]-H[a])/.008 for a,j,p in samples]
  return np.r_[errors(w,fit).ravel(),w*.95,depth]
 J=lil_matrix((len(fun(w)),len(w)),dtype='i')
 for col in [0,1]:
  ix=fit[:,col].astype(int)
  for k in range(6):
   for c in [0,1]:J[np.arange(len(fit))*2+c,ix*6+k]=1
 J[np.arange(2*len(fit)),np.repeat(fit[:,2].astype(int)+6*n,2)]=1
 J[2*len(fit)+np.arange(len(w)),np.arange(len(w))]=1
 for k,(a,j,_) in enumerate(samples):
  r=2*len(fit)+len(w)+k;J[r,j*6:j*6+6]=1;J[r,6*n+a]=1
 def metric(w):
  res=np.linalg.norm(errors(w,val),axis=1)
  return np.percentile(res,[50,90]).tolist()if len(res)else [0.,0.]
 new=least_squares(fun,w,bounds=(-3,3),jac_sparsity=J.tocsr(),loss='soft_l1',f_scale=1.5,max_nfev=18).x if len(fit)>24 else w
 before=metric(w);after=metric(new)
 ok=len(val)>=12 and sum(after)<sum(before) and after[0]<=before[0]*1.03
 X,H=poses(new if ok else w)
 rec=dict(matches=len(raw),check_matches=len(val),before=before,proposal=after,accepted=bool(ok),offset_mm=((H-base)*1000).tolist(),max_pose_shift_mm=float(np.max(np.linalg.norm(X[:,:3,3]-T[:,:3,3],axis=1))*1000))
 print(root,rec)
 save(root/'alignment.json',dict(**rec,cameras=X.tolist(),planes=H.tolist()))
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(2)as p:list(p.map(solve,scenes()))

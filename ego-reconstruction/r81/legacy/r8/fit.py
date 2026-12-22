from stereo import *
from scipy.optimize import least_squares,minimize
from scipy.spatial import cKDTree
from math import pi,cos,sin
from functools import lru_cache
def unit(x):return np.array(x)/np.linalg.norm(x)
def rot(a):return Rotation.from_euler('z',a).as_matrix()
def circle(N=192):
 a=np.arange(N)*2*pi/N;return np.stack((np.cos(a),np.sin(a),np.zeros(N)),axis=1)
def mask(k,i):return np.unpackbits(np.load(E/f'{k}_{i}_mask.npz')['bits'],axis=-1).astype(bool)
def frame(k,i,s='left'):
 q=read(E/f'{k}_cal.json');K,R,t=cam(q,i,s);K[:2]/=2;return K,R,t
def mat(k,i,s='left'):
 K,R,t=frame(k,i,s);return K@np.c_[R.T,-R.T@t]
def project(M,X):
 p=np.array(X)@M[:,:3].T+M[:,3];return p[...,:2]/p[...,2:]
def plane(M,uv,axis=2,z=0.):
 t=-np.linalg.inv(M[:,:3])@M[:,3]
 v=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(M[:,:3]).T
 return t+v*((z-t[axis])/v[:,axis])[:,None]
def axes(k):
 if k=='books': return np.array([.873,.22,-1.41]),rot(.116)
 return np.array([1.78,2.17,-.576]),rot(.046)
def local(k,i,s='left'):
 o,b=axes(k);M=mat(k,i,s);return np.c_[M[:,:3]@b,M[:,:3]@o+M[:,3]]
def rings(k,i,z,pts,r0,right=None,free=False):
 M=local(k,i);X=plane(M,pts,2,z);guess=[*X[:,:2].mean(0),r0,z]
 def err(p):
  x,y,r,h=p;xc=circle(384)*r+[x,y,h];f=[]
  for m,keys in [(M,pts),(local(k,i,'right'),right)]:
   if keys is None:continue
   pts2=project(m,xc);dist=cKDTree(pts2).query(keys)[0];f.extend(dist)
  return f+[(h-z)*(140 if free else 10000)]
 a=least_squares(err,guess,diff_step=.00001,max_nfev=200).x
 return a
def outline(mask):
 contours,_=cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
 return max(contours,key=cv2.contourArea)[:,0,:]
def toys():
 k='toys';M=local(k,0);M1=local(k,478);ms=mask(k,0);mt=mask(k,478)
 pts=[[147,231],[166,166],[195,130],[246,84],[326,49],[385,52],[453,79],[503,129],[530,194],[506,290],[439,352],[353,390],[279,389],[197,339],[158,285]]
 rim0=rings(k,0,.394,pts,.17,[[80,216],[131,126],[210,73],[283,52],[358,65],[419,107],[457,173],[452,259],[387,342],[270,392],[189,381],[111,320]],True)
 rim1=rings(k,478,.394,[[401,299],[414,280],[465,258],[624,274],[662,313],[619,347],[538,362],[465,347],[410,322]],.17,[[354,301],[373,276],[430,258],[580,272],[613,311],[568,350],[481,363],[392,343]],True)
 c=circle(512);ends=[pts,[[401,299],[414,280],[465,258],[624,274],[662,313],[619,347],[538,362],[465,347],[410,322]]]
 def rimerr(p):
  r,h=p[:2];ans=[]
  for a,i in enumerate([0,478]):
   x,y=p[2+a*2:4+a*2];xc=c*r+[x,y,h]
   u=project(local(k,i),xc);ans.extend(cKDTree(u).query(ends[a])[0])
   if a==1:ans.extend([(u[:,j].min()-t)for j,t in [(0,401),(1,256)]]);ans.extend([u[:,0].max()-662,u[:,1].max()-362])
  return ans+[(r-.16)*180,(h-.399)*110]
 rim=least_squares(rimerr,[.16,.399,*rim0[:2],*rim1[:2]],max_nfev=500).x
 def sphere(j,px,rad):
  p=outline(ms[j])[::2];v=np.c_[p,np.ones(len(p))]@np.linalg.inv(M[:,:3]).T;v/=np.linalg.norm(v,axis=1)[:,None];t=-np.linalg.inv(M[:,:3])@M[:,3]
  def err(z):
   x,y,r=z;D=np.array([x,y,r])-t;return 800*(np.linalg.norm(np.cross(D,v),axis=-1)-r)
  z=least_squares(err,[*plane(M,[px],2,rad)[0,:2],rad],loss='cauchy',f_scale=2.2).x
  return z
 balls=[sphere(j,p,r)for j,(p,r)in enumerate(zip([(430,464),(559,257),(729,239),(632,303),(767,334),(565,151)],[.085,.083,.056,.051,.088,.067]))]
 info=dict(rim0=rim0,rim1=rim1,rim=rim,balls=balls)
 print('TOYS',rim0,rim1,rim, np.asarray(balls))
 for i,uv in [(0,[[334,510],[788,512],[830,451],[788,205],[147,181],[620,140],[590,193]]),(478,[[155,486],[384,487],[580,409],[715,509],[523,552],[510,469],[868,683]])]:print('floor',i,plane(local(k,i),uv))
 return info
def books():
 k='books';M=local(k,0);M1=local(k,360)
 rim=rings(k,0,.455,[[130,480],[231,345],[388,282],[529,302],[628,398],[662,525],[638,658],[111,614]],.4)
 print('BOOKS',rim)
 print('floor',plane(M,[[242,321],[689,449],[744,466],[18,380],[60,680],[824,484]]))
 print('shelf',plane(M1,[[423,190],[278,306],[789,378],[651,370],[750,584],[476,298]],2,.625))
 print('high',plane(M1,[[604,75],[829,159],[494,50],[934,188]],2,.928))
 print('standing',plane(M1,[[603,74],[831,158],[650,369],[478,302]],1,-1.027))
 print('shelf initial',plane(M,[[750,488],[886,478],[914,546],[837,677]],2,.625))
 out=[]
 for i,h,quad in [(90,.469,[[217,358],[337,319],[389,473],[248,535]]),(0,.476,[[298,413],[405,366],[482,511],[321,571]]),(30,.467,[[370,544],[542,508],[617,721],[405,808]]),(90,.468,[[688,380],[802,482],[689,599],[554,494]]),(0,.499,[[386,468],[514,385],[595,477],[454,582]])]:
  m=local(k,i);pts=plane(m,quad,2,h);a,b,c,d=pts;w=np.linalg.norm(a-b);l=np.linalg.norm(b-c);print(i,pts[:,:2],pts.mean(0),w,l,np.arctan2(*(b-a)[1::-1]));out.append(pts)
 return dict(rim=rim,quads=out)
if __name__=='__main__':
 np.set_printoptions(precision=4,suppress=True);save(E/'fits.json',dict(books=books(),toys=toys()))

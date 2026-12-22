from fit import *
import itertools
r=np.array([.083,.0875,.062,.054,.086,.073]);left,right=np.triu_indices(6,1)
def margin(v):
 x=v.reshape(-1,3);a=x[:,2];R=.116+.125*np.minimum(a,.386)
 return np.r_[R-r*1.009-np.linalg.norm(x[:,:2],axis=1),a-r-.0063,np.linalg.norm(x[left]-x[right],axis=1)-r[left]-r[right]-.00025]
target=np.array([[.043,.062,.373],[-.043,-.062,.385]])
M=local('toys',478)
def obj(v):
 x=v.reshape(-1,3)
 return (x[:,2]@r**2)*2+np.sum((x[4:]-target)**2)*.03
rng=np.random.default_rng(88);best=1e3
for rep in range(48):
 guess=rng.normal(0,.054,(6,3));guess[:,2]+=[.095,.19,.17,.139,.37,.39];guess[4:]=target
 opt=minimize(obj,guess.ravel(),constraints=[dict(type='ineq',fun=margin)],method='SLSQP',options=dict(ftol=1e-10,maxiter=200))
 x=opt.x.reshape(6,3)
 if min(margin(opt.x))<-.00001:continue
 uv=project(M,x+[.2162,.2114,0])
 score=np.linalg.norm(uv[4:]-np.array([[548,282],[521,319]]))+max(0,x[1,2]-.241)*190+max(0,-x[1,1]) * -6
 if score<best:
  best=score;print(rep,best,uv[4:],x.round(4),flush=True);save(E/'packing.json',dict(positions=x,radii=r,error=score,screen=uv))

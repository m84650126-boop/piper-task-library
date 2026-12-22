"""Two additional historical poses. Only extrinsics and intrinsics enter render."""
from common import *
views={}
for eye in ['left','right']:
 for i in [5,1037]:
  K,Q,t=camera(i,eye);_,b=initgeom();T=np.eye(4);T[:3,3]=local(t);T[:3,:3]=b.T@Q
  views[f'{eye}_{i}']=dict(T=T,K=K,pose='start' if i<500 else 'end')
(F/'release').mkdir(exist_ok=True)
save(F/'release/cameras.json',views)

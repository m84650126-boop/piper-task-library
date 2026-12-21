from common import *
import zipfile
f=F/'second';f.mkdir(exist_ok=True)
idx=read(P/'second.json')['indices'];se=C/'second';se.mkdir(exist_ok=True)
assert not set(idx)&set(cal['dev']+cal['train']+cal['reserved']+read(E/'extra.json')['train'])
views={};hashes={}
with zipfile.ZipFile('reference2.zip','w') as arc:
 for s in ['left','right']:
  cap=cv2.VideoCapture(str(C/(s+'.h264')))
  for i in range(max(idx)+1):
   assert cap.grab()
   if i not in idx:continue
   ok,a=cap.retrieve();assert ok
   k=f'{s}_{i}';dest=se/(k+'.png');cv2.imwrite(str(dest),a,[cv2.IMWRITE_PNG_COMPRESSION,2]);hashes[dest.name]=sha(dest);arc.write(dest,dest.name)
   K,Q,t=camera(i,s);_,b=initgeom();T=np.eye(4);T[:3,3]=local(t);T[:3,:3]=b.T@Q
   views[k]=dict(T=T,K=K,pose='start' if i<500 else 'end')
  cap.release()
save(f/'cameras.json',views);save(f/'hashes.json',hashes)

"""Post-hoc edge-spread audit. Never used to tune the candidate or unlock a gate."""
import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).parent/'code'))
from common import *
from hybrid import visibility
import cv2,numpy as np
def width(y,sign):
 # Pixel spacing is that of the reviewer image. Flat endpoints, single contrast step.
 a=y[:,:3].mean(1);b=y[:,-3:].mean(1);s=(b-a)*sign
 t=(y-a[:,None])/(b-a+1.e-6)[:,None]
 def cross(z):
  yes=(t[:,1:]>=z)&(t[:,:-1]<z);j=yes.argmax(1);idx=np.arange(len(t))
  return np.where(yes.sum(1)==1,j+(z-t[idx,j])/(t[idx,j+1]-t[idx,j]+1.e-9),np.nan)
 lo,hi,mid=cross(.10),cross(.90),cross(.50)
 slopes=np.diff(y,axis=1)*sign[:,None]
 peak=(slopes[:,1:-1]>slopes[:,:-2])&(slopes[:,1:-1]>=slopes[:,2:])&(slopes[:,1:-1]>=np.maximum(4,slopes.max(1)[:,None]*.4))
 gap=peak.shape[1]-1-peak[:,::-1].argmax(1)-peak.argmax(1)
 extra=(peak.sum(1)>1)&(gap>=3)
 ok=np.isfinite(lo+mid+hi)&(s>=16)&(abs(mid-8)<=3.25)&(hi>lo)&(hi-lo<=10)
 return hi-lo,s,extra,ok
def profile(images,region):
 xs=[]
 for turn in range(2):
  im=[np.ascontiguousarray(f.T if turn else f,dtype='f')for f in images]
  mask=region.T if turn else region
  ref=im[0];der=cv2.Sobel(ref,-1,1,0)/8;v=np.abs(der)
  pts=(v>=8)&(v==cv2.dilate(v,np.ones((1,11),'uint8')))&(np.abs(cv2.Sobel(ref,-1,0,1)/8)<.6*v)&mask
  pts[:,:10]=False;pts[:,-10:]=False
  r,c=np.where(pts);r,c=r[::3],c[::3]
  if not len(c):continue
  curves=[cv2.blur(y,(1,3))[r[:,None],c[:,None]+np.arange(-8,9)]for y in im]
  xs.append(np.array([width(y,np.sign(der[r,c]))for y in curves]))
 if not xs:return None
 return np.concatenate(xs,axis=2)
def summarize(data):
 z=np.concatenate([x for x in data if x is not None],axis=2)
 refok=(z[0,3]>0)&(z[0,2]==0)&(z[0,1]>=32)
 common=refok&(z[:,3]>0).all(0)
 if not common.any():return {'reference':int(refok.sum()),'matched':0}
 return dict(reference=int(refok.sum()),matched=int(common.sum()),width=np.median(z[:,0,common],1).tolist(),contrast=np.median(z[:,1,common],1).tolist(),matched_fraction=(z[:,3,refok]>0).mean(1).tolist(),double_peak=z[:,2,common].mean(1).tolist())
def audit(folder,tag):
 f=P(folder);report={};allrows=[]
 for key,v in read(f/'rounds'/(tag+'_metrics.json')).items():
  r=f/'runs'/key;rows=[]
  for j,m in enumerate(v['views'],1):
   n=m['eye']+'_'+str(m['frame']);a=f/'audit'/tag/key
   ref=cv2.imread(str(a/'reference'/(str(j)+'.jpg')),0);h,w=ref.shape
   msk=visibility(cv2.imread(str(r/'comparison'/(n+'_mask.png')),-1),len(read(r/'surfaces.json')))[0]
   region=cv2.erode(cv2.resize(msk.astype('uint8'),(w,h),interpolation=0),np.ones((19,19),'uint8'))>0
   def scale(path):
    v=cv2.resize(cv2.imread(str(path)),(w,h),interpolation=3)
    return cv2.imdecode(cv2.imencode('.jpg',v,[1,95])[1],0)
   im=[ref,scale(r/'comparison'/(n+'.png')),scale(r/tag/(n+'_mesh.png')),cv2.imread(str(a/'candidate'/(str(j)+'.jpg')),0)]
   rows.append(profile(im,region))
  report[key]=summarize(rows) if any(x is not None for x in rows)else {'matched':0}
 return report
if __name__=='__main__':
 for tag in sys.argv[2:]:
  v=audit(sys.argv[1],tag);print(tag,v);save(P(sys.argv[1])/'rounds'/(tag+'_edges.json'),v)

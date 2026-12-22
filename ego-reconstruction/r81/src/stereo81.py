"""Calibrated 3-D sampling in the original left view. Left-right consistency before aggregation."""
from pathlib import Path
import cv2, numpy as np, json, sys
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
def camera(q,i,s='left'):
 a=q['T'][s][i];K=np.array(q['K'][s],float).reshape(3,3)
 return K,Rotation.from_quat(a[4:]).as_matrix(),np.array(a[1:4])
def local_camera(q,i,origin,B,s='left'):
 K,R,t=camera(q,i,s)
 mat=np.eye(4);mat[:3,:3]=B.T@R;mat[:3,3]=(t-origin)@B
 return dict(K=K.tolist(),T=mat.tolist(),frame=i,side=s)
def load(case):return json.loads(Path('evidence',case+'_cal.json').read_text())
def image(case,q,i,side='left'):
 import hashlib
 if i not in q['train'] or min(abs(i-j) for j in q['reserved'])<=1:raise ValueError('isolated camera')
 p=Path('cache',case,f'{side}_{i}.png')
 if hashlib.sha256(p.read_bytes()).hexdigest()!=q['hashes'][p.name]:raise ValueError('changed')
 return cv2.imread(str(p))
def depth(case,q,i):
 K,Q,t=camera(q,i);J,B,u=camera(q,i,'right')
 sz=tuple(q['wh']);r,l,L,R,W,*_=cv2.stereoRectify(K,None,J,None,sz,B.T@Q,(B.T@(t-u)).reshape(3,1),flags=cv2.CALIB_ZERO_DISPARITY,alpha=0)
 def warp(s,a,b,c):
  m=cv2.initUndistortRectifyMap(a,None,b,c[:,:3],sz,cv2.CV_32FC2)[0]
  return cv2.remap(image(case,q,i,s),m,None,cv2.INTER_LINEAR),m
 left,m=warp('left',K,r,L);right,_=warp('right',J,l,R)
 def disp(a,b):
  return cv2.StereoSGBM_create(0,208,5,8*75,32*75,1,31,9,80,2,cv2.STEREO_SGBM_MODE_SGBM_3WAY).compute(a,b)/16.
 d=disp(left,right);dr=disp(right[:,::-1],left[:,::-1])[:,::-1]
 y,x=np.indices(d.shape,dtype=np.int32);xr=(x-d).round().astype(int).clip(0,d.shape[1]-1)
 valid=(abs(d-dr[y,xr])<1.5)&(d>16)&(d<201)&(xr>0)
 z=cv2.reprojectImageTo3D(d.astype('f'),W)[valid]@r@Q.T+t;uv=m[valid]
 grid=np.zeros((728,960,3),'f');ix,iy=np.round(uv/2).astype('i').T;ok=(ix>=0)&(ix<960)&(iy>=0)&(iy<728);grid[iy[ok],ix[ok]]=z[ok]
 np.savez_compressed(f'evidence/depth_{i}.npz',xyz=grid,valid=valid.mean())
 return grid
def basis(angle):
 a=np.deg2rad(angle);c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def peak(x):
 h,b=np.histogram(x,range=(-4,4),bins=1600);h=gaussian_filter1d(h.astype(float),2)
 ids=np.argwhere((h>np.roll(h,1))&(h>np.roll(h,-1))).ravel()
 return [(round(float(b[n]+.0025),4),round(float(h[n])))for n in ids[h[ids].argsort()[-4:][::-1]]]
def summary(case):
 chunks=[]
 for p in sorted(Path('evidence').glob('depth_*.npz')):
  f=np.load(p);xyz=f['xyz'];x=xyz[xyz[:,:,2]!=0][::12];chunks.append(x)
  print(p.stem,round(float(f['valid']),3),peak(x[:,2]))
 X=np.vstack(chunks)
 start=-35 if case=='cup' else 205
 def scan(angle):
  x=X[::4]@basis(angle);a=peak(x[:,1])
  return a[0][1],angle,a
 print('wall',sorted([scan(a) for a in np.arange(start-20,start+20,.25)],reverse=True)[:3])
if __name__=='__main__':
 cv2.setNumThreads(4);case=sys.argv[1];q=load(case)
 for i in sys.argv[2:]:depth(case,q,int(i))
 summary(case)

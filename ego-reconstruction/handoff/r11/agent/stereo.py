from pathlib import Path
import json,os,cv2,numpy as np,sys,hashlib
from scipy.spatial.transform import Rotation
A=Path(__file__).resolve().parents[1];C=Path(os.getenv('C',str(A/'evidence')));E=A/'evidence'
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def save(p,a):Path(p).write_text(json.dumps(a,default=lambda v:v.tolist(),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cam(q,i,s='left'):
 v=q['T'][s][i];return np.reshape(q['K'][s],(3,3)),Rotation.from_quat(v[4:]).as_matrix(),np.array(v[1:4])
def img(k,q,i,s='left',test=False):
 assert i in q['reserved' if test else 'train'];p=C/k/f'{s}_{i}.png';assert sha(p)==q['hashes'][p.name]
 return cv2.imread(str(p))
def match(k,q,i):
 import open3d as o3
 o3.utility.random.seed(834)
 K,Q,t=cam(q,i);J,B,u=cam(q,i,'right');size=tuple(q['wh'])
 r,l,L,R,W,*_=cv2.stereoRectify(K,None,J,None,size,B.T@Q,(B.T@(t-u)).reshape(3,1),flags=cv2.CALIB_ZERO_DISPARITY,alpha=0)
 def warp(s,a,b,c):
  m=cv2.initUndistortRectifyMap(a,None,b,c[:,:3],size,cv2.CV_32FC2)[0]
  return cv2.remap(img(k,q,i,s),m,None,cv2.INTER_LINEAR),m
 left,m=warp('left',K,r,L);right,_=warp('right',J,l,R)
 def disp(a,b):
  return cv2.StereoSGBM_create(0,240,5,8*75,32*75,1,31,9,80,2,cv2.STEREO_SGBM_MODE_SGBM_3WAY).compute(a,b)/16.
 d=disp(left,right);dr=disp(right[:,::-1],left[:,::-1])[:,::-1]
 y,x=np.indices(d.shape);xr=(x-d).round().astype(int).clip(0,d.shape[1]-1)
 mask=(abs(d-dr[y,xr])<1.5)&(d>12)&(d<230)&(xr>0)
 z=(cv2.reprojectImageTo3D(d.astype('f'),W)[mask]@r@Q.T+t);uv=m[mask]
 a=o3.geometry.PointCloud();a.points=o3.utility.Vector3dVector(z);a.colors=o3.utility.Vector3dVector(left[mask,::-1]/255.)
 a=a.voxel_down_sample(.004);out=[]
 grid=np.zeros((728,960,3),'f');ix,iy=np.round(uv/2).astype('i').T;ok=(ix>=0)&(ix<960)&(iy>=0)&(iy<728);grid[iy[ok],ix[ok]]=z[ok]
 np.savez_compressed(E/f'{k}_{i}.npz',xyz=grid)
 for count in range(7):
  if len(a.points)<350:break
  par,idx=a.segment_plane(.005,3,700)
  pts=np.asarray(a.points)[idx]
  mid=np.median(pts,0)
  out.append(dict(n=len(idx),plane=par,center=mid));a=a.select_by_index(idx,invert=True)
 print(k,i,mask.mean(),np.round(out[0]['plane'],4),flush=True)
 return dict(planes=out,fraction=mask.mean(),baseline=np.linalg.norm(u-t))
if __name__=='__main__':
 cv2.setNumThreads(5)
 for k in sys.argv[1:]:
  q=read(E/(k+'_cal.json'))
  save(E/(k+'_planes.json'),{i:match(k,q,i)for i in [0,q['train'][6],q['N']-1]})

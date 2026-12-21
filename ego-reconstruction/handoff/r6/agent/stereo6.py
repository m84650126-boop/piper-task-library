from common import *
import open3d as o3
o3.utility.random.seed(663)
def match(i):
 K,Q,t=camera(i);J,B,u=camera(i,'right')
 size=(1920,1456)
 r,l,L,R,W,*_=cv2.stereoRectify(K,None,J,None,size,B.T@Q,(B.T@(t-u)).reshape(3,1),flags=cv2.CALIB_ZERO_DISPARITY,alpha=0)
 def warp(s,a,b,c):
  m=cv2.initUndistortRectifyMap(a,None,b,c[:,:3],size,cv2.CV_32FC2)[0]
  return cv2.remap(image(i,s),m,None,cv2.INTER_LINEAR),m
 left,m=warp('left',K,r,L);right,_=warp('right',J,l,R)
 def disp(a,b,k):
  sg=cv2.StereoSGBM_create(k,192,5,8*75,32*75,1,31,9,100,2,cv2.STEREO_SGBM_MODE_SGBM_3WAY)
  return sg.compute(a,b)/16.
 d=disp(left,right,0);dr=disp(right,left,-192)
 y,x=np.indices(d.shape);xr=(x-d).round().astype(int).clip(0,d.shape[1]-1)
 mask=(abs(d+dr[y,xr])<1.25)&(d>33)&(d<175)&(xr>0)
 z=(cv2.reprojectImageTo3D(d.astype('f'),W)[mask]@r@Q.T+t)
 uv=m[mask]
 np.savez_compressed(C/f'dense{i}.npz',xyz=z.astype('f'),uv=uv)
 a=o3.geometry.PointCloud();a.points=o3.utility.Vector3dVector(z);a.colors=o3.utility.Vector3dVector(left[mask,::-1]/255.)
 a=a.voxel_down_sample(.003)
 o3.io.write_point_cloud(str(E/f'stereo{i}.ply'),a,compressed=True)
 print('pair',i,len(a.points),np.round(mask.mean(),3))
 out=[]
 for count in range(8):
  if len(a.points)<400:break
  par,idx=a.segment_plane(.006,3,800)
  pts=np.asarray(a.points)[idx]
  mid=np.median(pts,0)
  print(len(idx),np.round(par,4),np.round(mid,3))
  out.append(dict(n=len(idx),plane=par,center=mid));a=a.select_by_index(idx,invert=True)
 return dict(planes=out,fraction=mask.mean())
save(E/'planes.json',{i:match(i) for i in [0,1043,110]})

"""Anisotropic 3D Gaussian splatting. Optimize actual camera rasterizations against visible training rays."""
from common import *
import numpy as np,cv2,torch
from gsplat import rasterization
cv2.setNumThreads(2);torch.set_num_threads(2)
def gpu(x):return torch.as_tensor(np.ascontiguousarray(x),dtype=torch.float32,device='cuda')
def render(params,T,K,w,h,depth=False):
 means,quats,scales,opacity,rgb,angular=params
 direction=torch.nn.functional.normalize(T[:3,3]-means,dim=1)
 colors=(rgb+(angular*direction).sum(1,keepdim=True)).clamp(.001,.999)
 return rasterization(means,quats,scales,opacity,colors,torch.linalg.inv(T)[None],K[None],w,h,near_plane=.06,far_plane=12.,packed=False,eps2d=.16,render_mode='RGB+ED' if depth else 'RGB')[:2]
def load(path):
 z=np.load(path)
 return tuple(gpu(z[k])for k in ['xyz','wxyz','sigma','opacity','rgb','angular'])

"""Search a training-only, calibrated 3D curve translation using robust projected ridge support."""
from boot import *
import cv2
from surfaces import project
from video import Run
def ridge(im,uv):
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('f')
    v=np.gradient(uv,axis=1)
    n=np.stack([-v[:,:,1],v[:,:,0]],2)/np.maximum(np.linalg.norm(v,axis=2,keepdims=True),.01)
    def g(k):return cv2.remap(gray,(uv+k*n).astype('f'),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    valid=((uv>6)&(uv<np.array(gray.shape[::-1])-6)).all(2)
    d=.5*(g(-4)+g(4))-g(0)-.35*abs(g(-4)-g(4))
    return np.mean(valid*np.clip(d,0,16),1)
def refine(anchor,yaw,centre):
    run=Run('all');C=np.load(run.job['calibration']['file'])['C']
    t=np.linspace(.07,np.pi-.07,62)
    curve=np.stack([-.256-.064*np.cos(t),np.full_like(t,-.045),.241-.064*np.sin(t)],1)
    dx,dz=np.meshgrid(np.arange(-.024,.026,.002),np.arange(-.082,.001,.002))
    shifts=np.c_[dx.ravel(),dx.ravel()*0,dz.ravel()]
    xyz=(curve[None]+centre+shifts[:,None])@Rot.from_euler('z',yaw).as_matrix().T+[*anchor,0]
    ids=sorted(run.train)[::9];scores=[]
    for i in ids:scores.append(ridge(run.frame(i),project(xyz,C[i],run.K)))
    values=np.mean(scores,axis=0);j=int(values.argmax())
    return dict(translation=shifts[j],support=values[j],before=values[np.argmin(np.linalg.norm(shifts,axis=1))],train=ids)

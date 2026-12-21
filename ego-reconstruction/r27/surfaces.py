"""Plane sampling, bounded robust multi-view fusion, and generic mask utilities."""
from boot import *
import cv2,warnings
def project(x,C,K):
    a=(x-C[:3,3])@C[:3,:3]
    return ((a@K.T)[...,:2]/np.maximum(.001,a[...,2:])).astype('f')
def plane(center,U,V,width):
    height=round(width*np.linalg.norm(V)/np.linalg.norm(U))
    u,v=np.meshgrid(np.linspace(-.5,.5,width),np.linspace(.5,-.5,height))
    return np.array(center)+u[...,None]*np.array(U)+v[...,None]*np.array(V)
def texture(run,C,ids,xyz):
    samples=[]
    for i in ids:
        im=run.frame(i)
        uv=project(xyz,C[i],run.K)
        rgb=cv2.remap(im,uv,None,cv2.INTER_CUBIC)
        rgb=np.where((rgb.max(2)>0)[...,None],rgb,np.nan)
        samples.append(rgb)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        return np.nan_to_num(np.nanmedian(samples,axis=0),nan=120).clip(0,255).astype('uint8')
def fit_board(run,C,ids,depth):
    samples=[]
    for i in ids:
        im=run.frame(i)
        y,x=np.indices(im.shape[:2])
        label=(np.max(im,axis=2)<82)&(y<im.shape[0]*.42)
        contours=cv2.findContours(label.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
        if not contours:continue
        pts=max(contours,key=cv2.contourArea)[:,0,:]
        if len(pts)<15:continue
        p=np.c_[pts,np.ones(len(pts))]@np.linalg.inv(run.K).T@C[i,:3,:3].T
        p=C[i,:3,3]+p*((depth-C[i,1,3])/p[:,1:2])
        low=np.quantile(p[:,2],.08)
        near=p[p[:,2]<low+.025]
        if len(near)>5 and .08<low<.45:
            samples.append([near[:,0].min(),near[:,0].max(),low])
    return dict(fit=np.median(samples,0) if samples else None,samples=len(samples))
def evidence(run,C,init,out):
    T=Rot.from_euler('z',init[2]).as_matrix()
    p=[*init[:2],0]
    for label,center,u,v,ids in [
        ('field',[0,.028,.019],[.303,0,0],[0,.112,0],[0,3,6,9,12,15,18]),
        ('print',[0,-.0065,.02675],[.35,0,0],[0,.235,0],[65,70,75,78,81,84,86,90]),
        ('rest',[0,-.077,.0165],[.34,0,0],[0,.086,0],[6,9,12,15,18,21])]:
        arr=texture(run,C,ids,plane(center,u,v,500)@T.T+p)
        if label=='print':
            # Suppress skin, glare and cast shadows outside the central print.
            h,w=arr.shape[:2];y,x=np.indices((h,w))
            luminance=cv2.cvtColor(arr,cv2.COLOR_BGR2GRAY)
            mask=(abs(x-w*.5)<.114*w)&(abs(y-h*.5)<.095*h)
            ink=np.clip((cv2.GaussianBlur(luminance,(55,55),8).astype(float)-luminance-15)*2.8,0,165)
            arr=np.clip(np.array([220.,211.,199.])[None,None,:]-np.where(mask,ink,0)[...,None],0,255).astype('uint8')
        cv2.imwrite(str(out/(label+'.png')),arr)
    return fit_board(run,C,[0,6,12,18,24,30,36,42],.78)

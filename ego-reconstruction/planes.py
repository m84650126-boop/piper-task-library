"""Symmetric depth sweep for cameras with significant forward motion."""
import cv2,numpy as np

def sweep(a,b,K,C,D):
    h,w=a.shape[:2];W,H=w//2,h//2
    def luminance(rgb):
        gray=cv2.cvtColor(cv2.resize(rgb,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY).astype('f')
        return gray+.5*(gray-cv2.GaussianBlur(gray,(7,7),1.6))
    A,B=map(luminance,[a,b])
    K=np.diag([.5,.5,1])@K
    y,x=np.indices((H,W),dtype='f')
    rays=np.stack([x,y,np.ones_like(x)],-1)@np.linalg.inv(K).T
    def search(img,other,pose):
        uv=(rays@pose[:3,:3].T@K.T).astype('f')
        t=(K@pose[:3,3]).astype('f')
        cost=np.full((H,W),1e5,'f');worst=np.zeros_like(cost)
        idx=np.zeros_like(cost)
        for inv in np.linspace(.5,4.5,84,dtype='f'):
            p=uv+t*inv
            u,v=p[:,:,0]/p[:,:,2],p[:,:,1]/p[:,:,2]
            sample=cv2.remap(other,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=255)
            loss=cv2.blur(np.minimum(abs(img-sample),40),(7,7))
            loss[(u<3)|(v<3)|(u>=W-3)|(v>=H-3)]=100
            pick=loss<cost
            idx[pick]=inv
            cost=np.minimum(cost,loss);worst=np.maximum(worst,np.minimum(25,loss))
        z=1/idx
        z[(idx<=.5)|(idx>=4.5)|(cost>11)|(worst-cost<3)]=0
        return z
    pose=np.linalg.inv(D)@C
    Z=search(A,B,pose);other=search(B,A,np.linalg.inv(pose))
    P=(rays*Z[:,:,None])@pose[:3,:3].T+pose[:3,3]
    uv=P@K.T
    q=uv[:,:,:2]/np.maximum(uv[:,:,2:],1e-5)
    rev=cv2.remap(other,q.astype('f'),None,cv2.INTER_NEAREST)
    Z[(rev<=0)|(abs(rev-P[:,:,2])>.035+.045*P[:,:,2])|(np.linalg.norm(q-np.stack([x,y],-1),axis=2)<2)]=0
    return cv2.resize(Z,(w,h),interpolation=cv2.INTER_NEAREST)

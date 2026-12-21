"""Fit a shared wood detail atlas from training rays. Keep confidence and synthesized regions separate."""
import cv2,numpy as np
from review import save
import warnings
def wood(run,C,out):
    x,y=np.meshgrid(np.linspace(-1.76,.656,1050),np.linspace(.812,-.368,518))
    world=np.stack([x,y,np.zeros_like(x)],-1)
    stack=[];ids=sorted(run.train)[::5]
    for i in ids:
        a=run.frame(i)
        p=(world-C[i,:3,3])@C[i,:3,:3]@run.K.T
        uv=p[:,:,:2]/np.maximum(.05,p[:,:,2:])
        bgr=cv2.remap(a,uv.astype('f'),None,cv2.INTER_LINEAR)
        h,s,v=cv2.split(cv2.cvtColor(bgr,cv2.COLOR_BGR2HSV))
        # Suppress specular highlights, dynamic skin, the computer and desk fittings.
        m=(h>=9)&(h<=29)&(s>=24)&(s<=117)&(v>53)&(v<174)&(p[:,:,2]>.1)
        m=cv2.erode(m.astype('uint8'),np.ones((6,6),'uint8'))>0
        grey=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY).astype('f')
        detail=grey-cv2.GaussianBlur(grey,(39,39),7)
        stack.append(np.where(m,detail,np.nan))
    stack=np.stack(stack)
    count=np.isfinite(stack).sum(0)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        detail=np.nan_to_num(np.nanmedian(stack,0))
    gen=np.random.default_rng(25)
    noise=gen.normal(0,1,size=x.shape).astype('f')
    grain=cv2.GaussianBlur(noise,(43,3),10,sigmaY=.42)
    grain/=max(.001,grain.std())
    strength=cv2.GaussianBlur(np.clip((count.astype('f')-2)/5,0,1),(19,19),4)
    color=np.clip(142+1.9*strength*np.clip(detail,-8,8)+grain*2.2,85,185)
    bgr=np.stack([.72*color,.86*color,color],-1).astype('uint8')
    cv2.imwrite(str(out/'wood.png'),bgr)
    cv2.imwrite(str(out/'wood_samples.png'),count.astype('uint8'))
    save(out/'appearance.json',dict(train=ids,three_or_more=float((count>=3).mean()),mode='training high-pass and synthetic fibre, global base colour assumed'))

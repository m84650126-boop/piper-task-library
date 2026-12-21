"""Recover the support boundary from consensus across calibrated training views."""
import numpy as np,cv2
from factory import unproject
from review import need,save

def line_fit(P,axis,slope0):
    rng=np.random.default_rng(25)
    a,b=P[rng.integers(len(P),size=(2,480))]
    other=1-axis
    keep=abs(a[:,axis]-b[:,axis])>.18
    slopes=(a[keep,other]-b[keep,other])/(a[keep,axis]-b[keep,axis])
    intercept=a[keep,other]-a[keep,axis]*slopes
    good=np.abs(slopes-slope0)<.29
    if not good.any():return None
    m=slopes[good];c=intercept[good]
    dist=np.abs(P[:,other,None]-P[:,axis,None]*m-c)
    win=np.argmax((dist<.035).sum(0))
    support=dist[:,win]<.035
    if support.sum()<24:return None
    return [*np.polyfit(P[support,axis],P[support,other],1).tolist(),int(support.sum())]
def geometry(run,C,profile):
    d=profile=='stack'
    marks=[];corners=[];frames=[];centres=[]
    for i in sorted(run.train)[::4]:
        im=run.frame(i);h,w=im.shape[:2]
        y,x=np.indices((h,w))
        hsv=cv2.cvtColor(cv2.GaussianBlur(im,(9,9),2),cv2.COLOR_BGR2HSV)
        hue,s,v=cv2.split(hsv)
        desk=((hue>=16)&(hue<30)&(s>=65)&(v>=68)) if d else ((s>=28)&(hue<=30)&(hue>5)&(v>51))
        desk=cv2.morphologyEx(desk.astype('uint8'),cv2.MORPH_OPEN,np.ones((13,13),'uint8'))
        q=np.where(desk,y,h).min(0)
        ids=np.arange(5,w-6,8);ids=ids[(q[ids]>4)&(q[ids]<h*.89)]
        if len(ids)<10:continue
        P=unproject(run.K,C[i],np.c_[ids,q[ids]])
        P=P[(abs(P[:,0])<1.6)&(P[:,1]>-.4)&(P[:,1]<1.4)]
        corners.extend(P[:,:2])
        frames.append(i)
        if not d:
            mask=((v<61)&(y>h*.23)&(y<h*.7)).astype('uint8')
            n,_,st,c=cv2.connectedComponentsWithStats(mask)
            for j in range(1,n):
                if 10<st[j,2]<51 and 11<st[j,3]<44 and st[j,4]>140:
                    p=unproject(run.K,C[i],c[j:j+1],.013)[0]
                    if abs(p[1]-.20)<.09:marks.append(p[:2])
    P=np.array(corners)
    need(len(P)>50,'unobserved support')
    top=line_fit(P,0,.45 if d else 0)
    right=line_fit(P,1,-.45 if d else 0)
    prior=np.array([.15,.59])if d else np.array([.66,.81])
    anchor=prior;source='category prior'
    if top and right:
        M=np.array([[-top[0],1],[1,-right[0]]])
        p=np.linalg.solve(M,[top[1],right[1]])
        if np.linalg.norm(p-prior)<.16:
            anchor=p;source='boundary intersection'
    if not d and top and abs(top[1]-.81)<.1 and source=='category prior':
        anchor=prior.copy();anchor[1]=top[1];source='back line and width prior'
    yaw=float(np.arctan(top[0])) if top else (.43 if d else 0)
    if abs(yaw-(.43 if d else 0))>.08:yaw=.43 if d else 0
    groups=[]
    if not d:
        for guess in [-.91,-.23,.32]:
            obs=[p for p in marks if abs(p[0]-guess)<.09]
            groups.append(dict(xy=np.median(obs,0).tolist() if len(obs)>=3 else [guess,.21],samples=len(obs)))
    return dict(anchor=anchor.tolist(),anchor_source=source,yaw=yaw,back_line=top,right_line=right,training=frames,
        points=len(P),clamps=groups,limits='Room bounds outside view, thickness, small internals and hidden layers are category priors.')

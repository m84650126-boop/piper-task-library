"""Fit closed-lid and folded-stack poses on training frames, in calibrated coordinates."""
import cv2,numpy as np
from scipy.spatial.transform import Rotation,Slerp
from review import sha,need
from pathlib import Path

def hom(R,t):
    T=np.eye(4);T[:3,:3]=R;T[:3,3]=t
    return T
def lid(a,C,K,version):
    b,g,r=cv2.split(a.astype('float32'))
    m=((g>99)&(b>r+4)&(g>r)).astype('uint8')
    m[:int(len(m)*.39)]=0
    n,l,s,cent=cv2.connectedComponentsWithStats(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),'uint8')))
    candidates=[j for j in range(1,n) if .14*a.shape[1]<s[j,2]<.36*a.shape[1] and s[j,4]>.012*m.size and cent[j,1]>.51*a.shape[0]]
    if not candidates:return
    j=max(candidates,key=lambda v:s[v,4])
    y,x=np.where(l==j);z=np.c_[x,y].astype(float)
    q=np.array([z[np.argmin(z@u)] for u in [[1,1],[-1,1],[-1,-1],[1,-1]]])
    # Prefer a nearly level solution during the initial tabletop phase.
    X=np.array([[-.175,.1175,0],[.175,.1175,0],[.175,-.1175,0],[-.175,-.1175,0]])
    _,rv,tv,_=cv2.solvePnPGeneric(X,q,K,None,flags=cv2.SOLVEPNP_IPPE)
    opts=[]
    for w,t in zip(rv,tv):
        R=C[:3,:3]@cv2.Rodrigues(w)[0];p=C[:3,:3]@t.ravel()+C[:3,3]
        if not np.isfinite(p).all() or R[2,2]<.65 or p[2]<-.09:continue
        err=np.linalg.norm(cv2.projectPoints(X,w,t,K,None)[0][:,0]-q,axis=1).mean()
        score=err+10*(1-R[2,2])+80*max(.026-p[2],0)
        if version>1 and p[2]<.075: score+=30*(1-R[2,2])
        opts.append((score,R,p))
    if not opts:return
    _,R,p=min(opts,key=lambda x:x[0])
    if p[2]<.057:
        # Backproject centre onto the closed lid plane without tilting the support.
        ray=C[:3,:3]@np.linalg.solve(K,np.r_[q.mean(0),1])
        p=C[:3,3]+ray*(.02655-C[2,3])/ray[2]
        R=Rotation.from_euler('z',np.arctan2(R[1,0],R[0,0])).as_matrix()
    return hom(R,p-R@np.array([0,-.0065,.02655]))
def seam(a,C,K,version):
    b,g,r=cv2.split(a.astype('float32'))
    y,x=np.where((r>124)&(r>1.85*g)&(b>.93*g)&(np.arange(len(g))[:,None]>.445*len(g)))
    if len(x)<55:return
    top=np.percentile(y,1);bottom=np.percentile(y,95)
    if bottom-top<48:return
    uv=np.array([[np.median(x[y<top+12]),top,1],[np.median(x[y>bottom-10]),bottom,1]])
    rays=uv@np.linalg.inv(K).T@C[:3,:3].T
    t=C[:3,3];far,near=t+rays*((.016-t[2])/rays[:,2:])
    if abs(far[0]-near[0])>.085 or abs(far[1]-.165)>.105:return
    yaw=np.clip(np.arctan2(near[0]-far[0],far[1]-near[1]),-.19,.19)
    R=Rotation.from_euler('z',yaw).as_matrix()
    pos=far-R@np.array([.16,.157,.016])
    if abs(pos[0])>.64:return
    return hom(R,pos)
def fit(run,profile,version):
    cal=run.job['calibration'];p=Path(cal['file'])
    need(sha(p)==cal['sha256'],'calibration changed')
    C=np.load(p)['C']
    f=lid if profile=='hinge' else seam
    track={}
    for i in sorted(run.train):
        if profile=='hinge' and i<run.job.get('closed_from',60):continue
        T=f(run.frame(i),C[i],run.K,version)
        if T is not None:track[i]=T
    need(len(track)>=6,'too few detections')
    return C,track
def pose(track,t,profile,version):
    ids=sorted(track)
    j=np.searchsorted(ids,t)
    if j==len(ids) and profile=='stack' and t-ids[-1]<=2 and len(ids)>=3:
        # A stationary tracked support may be carried for at most two end frames.
        last=ids[-3:]
        need(np.max(np.ptp([track[i][:3,3] for i in last],axis=0))<.01,'moving at endpoint')
        T=track[ids[-1]]
        return {'Towels / stationary lower layers':(T@hom(np.eye(3),[.417,0,0])).tolist(),
                'Top towel / XPBD':T.tolist()},last
    need(j>0 and j<len(ids),'unbracketed pose')
    lo,hi=ids[j-1:j+1]
    need(hi-lo<=42,'tracking loss')
    L,H=track[lo],track[hi]
    R=Slerp([lo,hi],Rotation.from_matrix([L[:3,:3],H[:3,:3]]))([t]).as_matrix()[0]
    p=L[:3,3]+(H[:3,3]-L[:3,3])*(t-lo)/(hi-lo)
    sources=[lo,hi]
    if profile=='stack' and version>1:
        near=[i for i in ids if abs(i-t)<=24 and np.linalg.norm(track[i][:3,3]-p)<.035]
        if len(near)>3:
            sources=sorted(set(sources+near))
            p=np.median([track[i][:3,3]for i in near],0)
            R=Rotation.from_matrix([track[i][:3,:3]for i in near]).mean().as_matrix()
    T=hom(R,p)
    if profile=='hinge':
        return {'Free chassis':T.tolist(),'Hinge axis':hom(np.eye(3),[0,.111,.023]).tolist()},sources
    # The mesh coordinates already compensate the lower stack parent's initial translation.
    lower=T@hom(np.eye(3),[.417,0,0])
    return {'Towels / stationary lower layers':lower.tolist(),'Top towel / XPBD':T.tolist()},sources

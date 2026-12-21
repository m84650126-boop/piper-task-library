"""Rail-local registration, in relative units. Train-only rail and movable asset extraction."""
import cv2,numpy as np
from review import save,need,sha
from tracks import hom
from agent import blender

def rail(a):
    h,s,v=cv2.split(cv2.cvtColor(a,cv2.COLOR_BGR2HSV))
    yy,xx=np.indices(v.shape)
    m=((s<90)&(v>86)).astype('uint8')
    lines=cv2.HoughLinesP(cv2.Canny(a,30,85),1,np.pi/720,30,minLineLength=78,maxLineGap=17)
    hypotheses=[]
    for x,y,u,w in [] if lines is None else lines.reshape(-1,4).astype(float):
        slope=(w-y)/(u-x+1e-8);mid=y+slope*(228-x)
        if -.6<slope<.25 and 27<mid<147:
            for shift in [-7,0,7]:
                row=mid+shift+slope*(np.arange(345)-228)
                sample=np.rint(row+np.arange(-4,5)[:,None]).astype(int)
                score=m[sample.clip(0,255),np.arange(345)].mean()
                hypotheses.append((score,slope,mid+shift))
    if not hypotheses:return
    score,slope,mid=max(hypotheses)
    if score<.54:return
    for _ in range(3):
        x=np.arange(10,303)
        rows=np.rint(mid+slope*(x-228)+np.arange(-14,15)[:,None]).astype(int)
        match=m[rows.clip(0,255),x]
        widths=match.sum(0);good=(widths>=7)&(widths<23)
        if good.sum()<50:return
        y=((rows*match).sum(0)/np.maximum(widths,1))
        slope,mid=np.polyfit(x[good]-228,y[good],1)
        width=np.median(widths[good])/np.hypot(1,slope)
    off=yy-mid-slope*(xx-228)
    # Neutral vertical post above the conveyor. Estimate its foot from the centreline.
    band=(xx>272)&(off<-8)&(off>-46)&(v>67)&(v<224)&(s<95)
    y,x=np.where(band)
    if len(x)<110:return
    p=float(np.median(x+.84*off[y,x]))
    return np.array([slope,mid,p,width,score])
def unproject(K,C,uv,z=0.):
    d=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T@C[:3,:3].T
    return C[:3,3]+d*((z-C[2,3])/d[:,2:])
def initial(K,obs,version):
    slope,mid,x,width,_=obs
    ang=np.arctan(slope);c,s=np.cos(ang),np.sin(ang)
    tilt=.15 if version==1 else .20
    X=np.array([c,s,0.]);Y=np.array([s*np.cos(tilt),-c*np.cos(tilt),np.sin(tilt)])
    R=np.column_stack([X,Y,np.cross(X,Y)])
    t=np.linalg.solve(K,[x,mid+(x-228)*slope,1])*K[0,0]*.1/np.clip(width,12,18)
    return np.linalg.inv(hom(R,t))

def track(a,b,pts):
    p=np.array(pts,'f').reshape(-1,1,2)
    g,h=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY)for x in (a,b)]
    q,x,e=cv2.calcOpticalFlowPyrLK(g,h,p,None,winSize=(17,17),maxLevel=2)
    q=q.reshape(-1,1,2)
    back,y,_=cv2.calcOpticalFlowPyrLK(h,g,q,None,winSize=(17,17),maxLevel=2)
    back=back.reshape(-1,1,2)
    mask=(x*y).ravel().astype(bool)&(np.linalg.norm(p-back,axis=2).ravel()<1.)&(e.ravel()<26)
    mask&=(q[:,0]>=0).all(1)&(q[:,0]<[a.shape[1],a.shape[0]]).all(1)
    return q[:,0],mask
def locate(a,b,K,C,obs):
    slope,mid,post,_,_=obs
    y,x=np.indices(a.shape[:2]);h,s,v=cv2.split(cv2.cvtColor(a,cv2.COLOR_BGR2HSV))
    mask=((abs(y-mid-slope*(x-228))<11)&(x<post-20))|((h>=65)&(h<110)&(s>65)&(v>32))
    p=cv2.goodFeaturesToTrack(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),600,.0004,5,mask=mask.astype('uint8')).reshape(-1,2)
    q,ok=track(a,b,p)
    X=unproject(K,C,p[ok]);Q=q[ok].astype(float)
    return solve(X,Q,K,C)
def solve(X,Q,K,C):
    test=np.arange(len(X))%3==2
    need(len(X)>=20,'insufficient anchors')
    inv=np.linalg.inv(C)
    if np.ptp(X[:,2])<1e-6:
        _,keep=cv2.findHomography(X[~test,:2],Q[~test],cv2.RANSAC,2.)
        need(keep is not None,'planar initialization')
        ii=np.where(~test)[0][keep.ravel()>0]
        ok,r,t=cv2.solvePnP(X[ii],Q[ii],K,None,cv2.Rodrigues(inv[:3,:3])[0],inv[:3,3].copy(),True)
    else:
        ok,r,t,ii=cv2.solvePnPRansac(X[~test],Q[~test],K,None,cv2.Rodrigues(inv[:3,:3])[0],inv[:3,3].copy(),True,
            iterationsCount=600,reprojectionError=2.5,flags=cv2.SOLVEPNP_ITERATIVE)
    need(ok and len(ii)>=12,'pose not supported')
    T=np.linalg.inv(hom(cv2.Rodrigues(r)[0],t.ravel()))
    err=np.linalg.norm(cv2.projectPoints(X[test],r,t,K,None)[0].reshape(-1,2)-Q[test],axis=1)
    med,p90=np.percentile(err,[50,90])
    return T,dict(matches=len(X),fit_inliers=len(ii),checks=len(err),median_px=float(med),p90_px=float(p90),passed=bool(med<=3 and p90<=6))
def sparse_check(model,i,a,b,K):
    im=next(im for im in model.images.values() if int(im.name[:-4])==i)
    pts=[p for p in im.points2D if p.has_point3D()]
    D=im.cam_from_world().inverse().matrix()
    q,m=track(a,b,[p.xy-.5 for p in pts])
    X=np.array([model.points3D[p.point3D_id].xyz for p in pts])
    T,d=solve(X[m],q[m].astype(float)+.5,K,hom(D[:,:3],D[:,3]))
    return dict(**d,c2w=T.tolist(),basis='sparse model only')
def instances(a,K,C,obs,version):
    if version>=2:
        from lattice import detail
        return detail(a,K,C,obs)
    h,s,v=cv2.split(cv2.cvtColor(a,cv2.COLOR_BGR2HSV))
    y,x=np.indices(v.shape)
    dist=y-obs[1]-obs[0]*(x-228)
    white=(v>188)&(s<103)&(np.abs(dist)>10)
    m=cv2.morphologyEx(white.astype('uint8'),cv2.MORPH_CLOSE,np.ones((5,5),'uint8'))
    out=[]
    for ct in cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        if cv2.contourArea(ct)<300:continue
        P=unproject(K,C,ct.reshape(-1,2),.005)
        centre,(w,h),theta=cv2.minAreaRect(P[:,:2].astype('f'))
        long,short=max(w,h),min(w,h)
        if short<.051 or long/short<1.45 or short>.44:continue
        if w<h:theta+=90
        if long>.58:kind='strip'
        elif .17<long<.58 and short<.24:kind='piece'
        else:continue
        ang=np.deg2rad(theta);u,vv=np.cos(ang),np.sin(ang)
        R=np.array([[u,-vv,0],[vv,u,0],[0,0,1]])
        out.append((kind,hom(R,[*centre,.006]),long,short))
    return out

def build(run,frames,version,out,sparse):
    K=run.K
    inventory={};rails={};states={};rows=[]
    for i in sorted(run.train):
        a=run.frame(i);ob=rail(a)
        if ob is None:continue
        C=initial(K,ob,version)
        vals=instances(a,K,C,ob,version)
        inventory[i]=vals
        rails[i]=ob.tolist()
    need(len(rails)>6,'rail registration')
    save(out/'rail.json',rails)
    dims={}
    for key in ['piece','strip']:
        sizes=np.array([[l,h]for obs in inventory.values() for k,_,l,h in obs if k==key])
        need(len(sizes)>=3,'rare object')
        dims[key]=np.median(sizes,axis=0).tolist()
    sparse_model=None
    if sparse:
        import pycolmap
        sparse_model=pycolmap.Reconstruction(sparse)
    poses=[]
    for n in frames:
        i=min(rails,key=lambda t:abs(t-n))
        need(abs(i-n)<=14,'no adjacent registered training frame')
        a,b=run.frame(i),run.frame(n,held=True)
        ob=rails[i]
        C0=initial(K,ob,version)
        C,test=locate(a,b,K,C0,ob)
        need(C[2,3]>.1 and test['median_px']<10,'registration failed preflight')
        diag=dict(frame=n,train=i,plane=test,approximate_train_pose=C0.tolist())
        if sparse_model is not None:
            try:diag['independent_sfm']=sparse_check(sparse_model,i,a,b,K)
            except (ValueError,StopIteration,cv2.error):diag['independent_sfm']=None
        rows.append(diag)
        states[i]=inventory[i]
        poses.append((run.view(n,C),i))
    save(out/'registration.json',rows)
    counts={k:max(sum(s==k for s,*_ in v)for v in states.values())for k in dims}
    def transforms(i):
        local={}
        for k,count in counts.items():
            objs=[T for kind,T,*_ in states[i] if kind==k]
            for j in range(count):
                # Explicit unobserved inventory slots are parked outside the capture volume.
                T=objs[j] if j<len(objs)else hom(np.eye(3),[15.+j*2.,0.,0.])
                local[k+str(j)]=T.tolist()
        return local
    save(out/'build.json',dict(version=version,dims=dims,counts=counts,initial=transforms(poses[0][1]),unit='relative, rail width 0.1',registered_train=len(rails)))
    blender('station_worker.py',out/'build.json')
    return [dict(**v,local_rigid=transforms(i),pose_sources=[i])for v,i in poses]

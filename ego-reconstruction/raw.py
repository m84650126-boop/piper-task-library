"""Unseeded RGB / stereo path. Camera sidecars or in-process calibrated SfM."""
from pathlib import Path
import cv2,numpy as np
from review import need,read,sha,save,rigid
from agent import blender
from tracks import fit,hom
from video import Run
import rebuild

def sfm(run,root):
    """Estimate relative cameras using training RGB only. Localize test frames after meshing."""
    import pycolmap as pc
    src=root/'frames';src.mkdir()
    for i in sorted(run.train):
        cv2.imwrite(str(src/f'{i:07d}.png'),run.frame(i))
    cfg=pc.ImageReaderOptions(camera_model='PINHOLE',camera_params=','.join(str(v)for v in run.job['K']))
    opt=pc.FeatureExtractionOptions(num_threads=4);opt.sift.peak_threshold=.003
    db=root/'map.db'
    pc.extract_features(db,src,reader_options=cfg,camera_mode=pc.CameraMode.SINGLE,extraction_options=opt,device=pc.Device.cpu)
    pc.match_sequential(db,pairing_options=pc.SequentialPairingOptions(overlap=9),matching_options=pc.FeatureMatchingOptions(num_threads=4),device=pc.Device.cpu)
    dest=root/'components';dest.mkdir()
    o=pc.IncrementalPipelineOptions();o.num_threads=4;o.ba_refine_focal_length=False;o.ba_refine_extra_params=False
    o.mapper.abs_pose_refine_focal_length=False;o.mapper.random_seed=25;o.min_model_size=4
    models=pc.incremental_mapping(db,src,dest,options=o)
    save(root/'models.json',{str(k):m.summary() for k,m in models.items()})
    need(bool(models),'insufficient parallax or texture')
    m=max(models.values(),key=lambda v:v.num_reg_images())
    poses={}
    for img in m.images.values():
        if not img.has_pose:continue
        T=img.cam_from_world().inverse().matrix()
        poses[int(img.name[:-4])]=hom(T[:,:3],T[:,3])
    return poses,m

def stereo(a,b,K,L,C,D):
    """Rectify either simultaneous eyes or a temporal pair and enforce bidirectional agreement."""
    h,w=a.shape[:2];size=(w,h)
    T=np.linalg.inv(D)@C
    need(np.linalg.norm(T[:3,3])>1e-5,'no baseline')
    l,r,P,Q,F,*_=cv2.stereoRectify(K,None,L,None,size,T[:3,:3].copy(),T[:3,3:].copy(),alpha=-1,flags=cv2.CALIB_ZERO_DISPARITY)
    vertical=abs(Q[1,3])>abs(Q[0,3]);sg=1 if Q[int(vertical),3]<0 else -1
    def prepare(image,K,R,P):
        maps=cv2.initUndistortRectifyMap(K,None,R,P,size,cv2.CV_32FC1)
        g=cv2.createCLAHE(2.,(8,8)).apply(cv2.cvtColor(image,cv2.COLOR_BGR2GRAY))
        u=cv2.remap(g,*maps,cv2.INTER_LINEAR)
        return u.T.copy() if vertical else u,maps
    A,M=prepare(a,K,l,P);B,N=prepare(b,L,r,Q)
    def disp(x,y,s):
        n=min(128,(x.shape[1]//48)*16)
        need(n>=16,'small frame')
        matcher=cv2.StereoSGBM_create(minDisparity=0 if s>0 else -n,numDisparities=n,blockSize=5,P1=200,P2=800,
            uniquenessRatio=10,speckleWindowSize=40,speckleRange=2,disp12MaxDiff=1,mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
        return matcher.compute(x,y).astype('f')/16
    x=disp(A,B,sg);y=disp(B,A,-sg)
    V,U=np.indices(x.shape,dtype='f')
    good=(abs(cv2.remap(y,U-x,V,cv2.INTER_LINEAR)+x)<1.25)&(x*sg>3)&(A>3)
    if vertical:x=x.T.copy();good=good.T
    xyz=cv2.reprojectImageTo3D(x,F)
    xyz[~np.isfinite(xyz)]=0
    cam=xyz@l
    depth=cam[:,:,2]
    good&=np.isfinite(depth)&(depth>.01)&(depth<99)&(M[0]>1)&(M[1]>1)&(M[0]<w-2)&(M[1]<h-2)
    i,j=[np.rint(v[good]).astype(int)for v in M]
    z=np.full((h,w),np.inf,'f')
    np.minimum.at(z,(j,i),depth[good])
    return np.where(np.isfinite(z),z,0.)

def labels(rgb,z,job,profile):
    b,g,r=cv2.split(rgb.astype('f'));h,s,v=cv2.split(cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV))
    y,x=np.indices(z.shape)
    out=np.zeros(z.shape,'i')
    skin=((h<22)|(h>168))&(s>48)&(v>44)&(r>g*1.14)&(y>len(z)*.42)
    out[skin]=-1
    if profile=='hinge':
        m=(g>99)&(b-r>4)&(g>r)&(y>.39*len(z))
    elif profile=='stack':
        m=(h>=21)&(h<44)&(s>125)&(v>95)&(y>.45*len(z))
    else:
        m=(s>100)&(v>80)&~skin
    l,ids,stats,_=cv2.connectedComponentsWithStats(m.astype('uint8'))
    for idx in np.argsort(-stats[:,4]):
        if idx==0 or not .005*z.size<stats[idx,4]<.33*z.size:continue
        f=ids==idx
        if profile:
            out[f]=1
            break
        # Stable palette indices only. Identity ambiguity is explicit in the resulting card.
        out[f]=1+int(np.median(h[f])//15)
    out[(z==0)]=-1
    return out

def build(run,frames,version,out):
    work=out/'evidence_data';work.mkdir()
    j=run.job;K=run.K;L=K
    profile=j.get('tracker')
    tracks={};model=None;right=None
    if profile:
        C,tracks=fit(run,profile,version)
    elif 'calibration' in j:
        p=Path(j['calibration']['file'])
        need(sha(p)==j['calibration']['sha256'],'calibration changed')
        C=np.load(p)['C']
    else:C,model=sfm(run,work)
    if len(j['media'])==2:
        need('right_from_left' in j,'supply calibrated stereo rig')
        right=np.asarray(j['right_from_left']);rigid(right)
        L=np.asarray(j['right_K'])
    ids=sorted(tracks or (run.train if model is None else C))
    need(len(ids)>=3,'too few views')
    rows=[];measurements=[]
    for i in np.array_split(ids,min(len(ids),j.get('keyframes',16))):
        i=int(i[len(i)//2])
        a=run.frame(i);pose=C[i]
        if right is not None:
            n=i;b=run.frame(i,1);other=pose@np.linalg.inv(right)
        else:
            def cost(k):
                delta=np.linalg.norm((C[k][:3,3]-pose[:3,3])@pose[:3,:2])
                return abs(delta-j.get('parallax',.045))+.22*(1-pose[:3,2]@C[k][:3,2])
            options=[k for k in ids if k!=i and np.linalg.norm(pose[:3,3]-C[k][:3,3])>1e-4]
            if not options:continue
            n=min(options,key=cost);b=run.frame(n);other=C[n]
        if right is None and model is None:
            from planes import sweep
            depth=sweep(a,b,K,pose,other)
        else:depth=stereo(a,b,K,L,pose,other)
        if model is None:depth[(depth<.12)|(depth>3)]=0
        seg=labels(a,depth,j,profile)
        if not (seg>=0).any():continue
        M=np.linalg.inv(tracks[i]) if tracks else np.eye(4)
        if profile:
            y,x=np.where(seg==1)
            p=np.c_[x,y,np.ones(len(y))]@np.linalg.inv(K).T*depth[y,x,None]
            T=M@pose
            p=p@T[:3,:3].T+T[:3,3]
            bounds=[.205,.16,.075] if profile=='hinge' else [.20,.21,.11]
            reject=(np.abs(p)>bounds).any(1)
            seg[y[reject],x[reject]]=-1
        f=work/f'{i}.npz'
        # Pixel coordinates remain in the native pinhole frame, no texture warping.
        np.savez_compressed(f,depth_m=depth,labels=seg,rgb=a[:,:,::-1])
        transforms={str(q):M.tolist()for q in np.unique(seg) if q>0}
        rows.append(dict(**run.view(i,pose),path=f.name,sha256=sha(f),to_initial=transforms))
        measurements.append(dict(left=i,paired=n,support=float((seg>=0).mean()),asset_pixels=int((seg>0).sum())))
    save(work/'support.json',measurements)
    need(len(rows)>=2,'no overlap')
    views=[]
    if model is not None:
        from factory import sparse_check
        for t in frames:
            i=min(ids,key=lambda i:abs(i-t))
            d=sparse_check(model,i,run.frame(i),run.frame(t,held=True),K)
            need(d['passed'],'held-out camera not localized')
            views.append(run.view(t,np.array(d['c2w'])))
    else:views=[run.view(t,C[t])for t in frames]
    spec=work/'depth.json'
    save(spec,dict(train=rows,views=views,prior_reviews=j['history'],voxel_m=j.get('voxel_m',.009),samples=j.get('samples',8)))
    tmp=work/'surface'
    rebuild.build(spec,tmp)
    with np.load(tmp/'mesh.npz')as m:
        cards={}
        for label in np.unique(m['labels']):
            pts=m['xyz'][m['labels']==label]
            cards[str(label)]=dict(vertices=len(pts),low=pts.min(0).tolist(),high=pts.max(0).tolist(),
                observed_surface_only=True,collision_verified=False)
    save(out/'surfaces.json',dict(cameras='relative SfM' if model is not None else 'calibrated',instances=cards,tracker=profile,
        ambiguity='hue groups may merge or split objects' if not profile else 'rest alignment only'))
    blender('mesh_worker.py',tmp)
    if tracks and '1' in cards:
        from tracks import pose as interpolate
        for view in views:
            local,source=interpolate(tracks,view['frame'],profile,version)
            root=local['Free chassis' if profile=='hinge' else 'Top towel / XPBD']
            view.update(local_rigid={'instance_1':root},pose_sources=source)
    import shutil
    shutil.copyfile(tmp/'render/final.blend',out/'render/final.blend')
    return views

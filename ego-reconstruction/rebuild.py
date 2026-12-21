"""Build a frozen coloured surface per label from calibrated training RGB-D frames."""
from pathlib import Path
import numpy as np
from review import read,save,sha,rigid,need
from lab import local

def build(spec,dest):
    cfg=read(spec)
    jobs=cfg['views']
    train=[s['frame'] for s in cfg['train']]
    test=[s['frame'] for s in jobs]
    need(len(set(train))==len(train)>=2 and len(set(test))==len(test)>=3 and
         not set(test).intersection(train+cfg['prior_reviews']),'split')
    need(not any('local_rigid' in j for j in jobs),'rebuild uses initial object state')
    step=cfg['voxel_m']
    need(0<step<1,'metric resolution')
    dest.mkdir(exist_ok=False,parents=True)
    source={}
    faces=[];points=[];offset=0
    for i,row in enumerate(cfg['train']):
        rigid(row['c2w']);C=np.array(row['c2w'])
        fx,fy,cx,cy=row['K']
        need(min(fx,fy)>0,'K')
        file=local(spec.parent,row['path'])
        digest=sha(file)
        need(digest==row['sha256'] and digest not in source.values(),'source')
        source[row['frame']]=digest
        with np.load(file,allow_pickle=False) as d:
            z,rgb,labels=d['depth_m'],d['rgb'],d['labels']
        need(rgb.shape==(*z.shape,3) and labels.shape==z.shape and z.ndim==2 and
             labels.dtype.kind in 'iu' and rgb.dtype==np.uint8,'RGB-D shapes or types')
        ok=np.isfinite(z)&(z>.01)&(z<100)&(labels>=0)
        y,x=np.where(ok)
        idx=np.full(z.shape,-1,int);idx[ok]=np.arange(len(y))+offset
        offset+=len(y)
        a,b,c,d=[p.ravel()for p in (idx[:-1,:-1],idx[:-1,1:],idx[1:,:-1],idx[1:,1:])]
        f=np.vstack([np.c_[a,c,b],np.c_[c,d,b]])
        faces.append(f[(f>=0).all(1)])
        P=np.c_[(x-cx)/fx,(y-cy)/fy,np.ones_like(x)]*z[ok,None]
        P=P@C[:3,:3].T+C[:3,3]
        for label in np.unique(labels[ok]):
            if label==0:continue
            T=row['to_initial'][str(label)]
            rigid(T);T=np.array(T)
            m=labels[ok]==label
            P[m]=P[m]@T[:3,:3].T+T[:3,3]
        points.append(np.c_[P,rgb[ok],labels[ok],np.full(len(x),i)])
    data=np.vstack(points);f=np.vstack(faces)
    # Keep only short edges within a single label. Require observations in multiple training frames.
    f=f[(np.ptp(data[f,6],axis=1)==0)&(np.linalg.norm(np.ptp(data[f,:3],axis=1),axis=1)<4*step)]
    keys=np.c_[np.rint(data[:,:3]/step),data[:,6]].astype('int64')
    _,v,counts=np.unique(keys,axis=0,return_inverse=True,return_counts=True)
    v=v.ravel()
    support=np.bincount(np.unique(np.c_[v,data[:,7].astype(int)],axis=0)[:,0])
    mean=np.column_stack([np.bincount(v,weights=c)/counts for c in data[:,:7].T])
    f=v[f];sf=np.sort(f,axis=1)
    _,ix=np.unique(sf,axis=0,return_index=True)
    f=f[ix];f=f[(np.diff(sf[ix],axis=1)>0).all(1)&(support[f]>=2).all(1)]
    need(len(f)>0,'no repeated geometry')
    keep,inv=np.unique(f,return_inverse=True)
    geom=dest/'mesh.npz'
    np.savez_compressed(geom,xyz=mean[keep,:3],rgb=mean[keep,3:6],labels=mean[keep,6].round().astype(int),faces=inv.reshape(-1,3))
    save(dest/'build.json',dict(sources=source,mesh=sha(geom),vertices=len(keep),triangles=len(f),views=jobs,train=train,
         samples=cfg.get('samples',12),prior_reviews=cfg['prior_reviews']))
    
def synthetic(folder):
    folder.mkdir(exist_ok=False,parents=True)
    y,x=np.mgrid[:120,:160]
    train=[];views=[]
    for i,shift in enumerate([-4,0,4,-6,1,6]):
        C=np.eye(4);C[0,3]=shift*.01
        row=dict(frame=i,K=[120,120,80,60],size=[160,120],c2w=C.tolist())
        if i>=3:
            views.append(row);continue
        label=((np.abs(x-80+shift*1.5)<26)&(np.abs(y-60)<26)).astype(int)
        colour=np.where(label[...,None]>0,[195,88,56],[55,155,186]).astype('uint8')
        f=folder/f'depth{i}.npz'
        np.savez(f,rgb=colour,labels=label,depth_m=np.where(label,.8,1.2))
        train.append(dict(**row,path=f.name,sha256=sha(f),to_initial={'1':np.eye(4).tolist()}))
    job=folder/'input.json'
    save(job,dict(train=train,views=views,prior_reviews=[],voxel_m=.012,samples=2))
    return job

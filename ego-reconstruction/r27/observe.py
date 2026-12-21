"""Extract passive evidence without writing video transforms into the simulator."""
from boot import *
import struct, cv2
from scipy.ndimage import gaussian_filter1d
from video import Run
from tracks import lid
from factory import unproject

def clock(path,n):
    b=path.read_bytes()
    i=8;ch={};name={}
    while i+9<len(b)-8:
        typ,size=struct.unpack_from('<BQ',b,i);i+=9
        if typ==7:
            key,count=struct.unpack_from('<HI',b,i)
            ch.setdefault(key,[]).extend(v[0] for v in struct.iter_unpack('<QQ',b[i+6:i+6+count]))
        if typ==4:
            key,_,size2=struct.unpack_from('<HHI',b,i)
            name[key]=b[i+8:i+8+size2].decode()
        i+=size
    ids=[k for k in ch if len(ch[k])==n and name.get(k,'').endswith('head_left/video')]
    print(name,[(k,len(ch[k])) for k in ch],flush=True)
    require(ids,'no timestamp channel')
    t=(np.asarray(ch[ids[0]],dtype=np.int64)-ch[ids[0]][0])*1e-9
    require(np.diff(t).min()>0,'timing')
    return dict(relative_s=t,channel=name[ids[0]],count=n,median_hz=1/np.median(np.diff(t)),clock_digest=sha(path))

def close_pose(r,C,i):
    """Fit the top edge to the support plane for a grasped, closed panel."""
    a=r.frame(i);b,g,red=cv2.split(a.astype(float))
    m=((g>105)&(b>red+4)&(g>red)).astype('uint8')
    m[:int(len(m)*.445)]=0
    contours=cv2.findContours(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
    q=max(contours,key=cv2.contourArea)[:,0]
    pts=unproject(r.K,C[i],q.astype(float),.02675)
    left,right=np.percentile(pts[:,0],[1,99])
    edge=pts[(pts[:,1]>np.percentile(pts[:,1],82))&(pts[:,0]>left+.012)&(pts[:,0]<right-.012)]
    s,b=np.polyfit(edge[:,0],edge[:,1],1)
    theta=np.arctan(s)
    x=(left+right)/2
    return [x+.111*np.sin(theta),b+s*x-.111*np.cos(theta),theta,0.]

def hinge(r,C,ids,q):
    # Robust stereo ridge tracking. Temporal continuity is a prior, not a force estimate.
    theta=np.arange(0,134,.5);a=np.deg2rad(theta[:,None])
    edge=np.stack(np.broadcast_arrays(np.linspace(-.052,.052,55)[None,:],.111-.235*np.cos(a),.023+.235*np.sin(a)),-1)
    edge=edge@Rot.from_euler('z',q[2]).as_matrix().T+[q[0],q[1],0]
    results=[]
    for i in ids:
        im=(edge-C[i,:3,3])@C[i,:3,:3];row=[]
        for s in [0,1]:
            p=im
            if s:
                T=np.array(r.job['right_from_left']);p=p@T[:3,:3].T+T[:3,3]
            K=np.array(r.job['right_K']) if s else r.K
            uv=((p@K.T)[:,:,:2]/p[:,:,2:]).astype('f')
            gray=cv2.cvtColor(r.frame(i,s),cv2.COLOR_BGR2GRAY)
            def line(d):return cv2.remap(gray,uv+np.float32([0,d]),None,cv2.INTER_LINEAR).astype(float)
            row.append(np.median(line(-1.4)-line(1.4),axis=1))
        results.append(row)
    S=np.array(results);cost=-S[0].mean(0)+20*(theta-np.rad2deg(q[3]))**2
    delta=theta[:,None]-theta[None,:];paths=[]
    for t in range(1,len(ids)):
        speed=delta/(ids[t]-ids[t-1])
        v=cost[:,None]+np.where((speed>=-.65)&(speed<7),1.1*(speed-1.6)**2,1e5)
        paths.append(v.argmin(0));cost=v.min(0)-S[t].mean(0)
    js=[cost.argmin()]
    for p in paths[::-1]:js.append(p[js[-1]])
    result=[]
    for i,j,s in zip(ids,js[::-1],S):
        nearby=np.where(abs(theta-theta[j])<=7)[0]
        lr=[theta[nearby[v[nearby].argmax()]]for v in s]
        result.append(dict(frame=i,deg=theta[j],lr=lr,valid=bool(s[:,j].mean()>=20 and abs(lr[0]-lr[1])<=3)))
    return result

def scan(root,timing):
    from initial import fit
    r=Run(root);C=np.load(r.job['calibration']['file'])['C']
    t=np.array(read(timing)['relative_s'])
    initial=fit(r,C[0])['xy_yaw_angle']
    pre=hinge(r,C,list(range(55)),initial)
    valid=[e for e in pre if e['valid']]
    f=np.array([e['frame']for e in valid]);q=np.deg2rad([e['deg'] for e in valid])
    # Whole-body movement is measured separately and is never a control input.
    movement=[]
    for i in sorted(r.train):
        x=r.frame(i)
        b,g,red=cv2.split(x.astype('float32'))
        y,u=np.indices(g.shape)
        skin=((red>g+5)&(red>b+10)&(red>47)&(u>180)&(u<880)&(y>330))
        m=((g>100)&(b>red+4)&(g>red)&(y>285)).astype('uint8')
        n,lab,st,cent=cv2.connectedComponentsWithStats(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7),'uint8')))
        k=1+np.argmax(st[1:,4])if n>1 else 0
        near=cv2.dilate((lab==k).astype('uint8'),np.ones((23,23),'uint8')) if k else m
        data=dict(frame=i,t=t[i],colour_proximity_px=int((skin&(near>0)).sum()),centre_px=None)
        if i>=50 and k and st[k,4]>6000:
            data['centre_px']=cent[k]
            T=lid(x,C[i],r.K,2)
            if T is not None:data['pose_hypothesis_m']=T[:3,3]
        movement.append(data)
    dense=np.arange(f[0],f[-1]+1);a=gaussian_filter1d(np.interp(dense,f,q),1.25)
    v=np.gradient(a,t[dense]);acc=np.gradient(v,t[dense])
    dump('observation.json',dict(used=len(movement),valid_angles=len(f),angle=pre,track=movement,window=f[[0,-1]],angle_range_deg=np.rad2deg([q.min(),q.max()]),speed95_rad_s=np.percentile(abs(v),95),speed_peak_rad_s=max(abs(v))))
    np.savez('observed_motion.npz',frame=dense,t=t[dense],angle=a,velocity=v,acceleration=acc)
if __name__=='__main__':
    dump('timing.json',clock(Path(sys.argv[1]),read('plan.json')['length']))
    scan(Path('all'),'timing.json')

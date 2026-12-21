"""Estimate planar translation and compare stereo support height. No simulator dependency in the fit."""
from observe import *
from surfaces import project
def stereo_z(left,right,K,C,T,K2,pixel):
    # Local fronto-parallel patch, epipolar offsets from a plane-height sweep.
    y,x=np.mgrid[-12:13,-29:30]
    uv=np.stack([x,y],-1).reshape(-1,2).astype('f')+pixel.astype('f')
    ray=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T
    dz=(ray@C[:3,:3].T)[:,2]
    levels=np.arange(-.03,.301,.002)
    depths=(levels[:,None]-C[2,3])/dz[None]
    coords=depths[...,None]*(ray@T[:3,:3].T)+T[:3,3]
    pix=coords@K2.T
    def norm(im,p):
        x=cv2.remap(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),p.astype('f'),None,cv2.INTER_LINEAR).astype(float)
        x-=x.mean(1,keepdims=True)
        return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1)
    score=norm(right,pix[...,:2]/pix[...,2:])@norm(left,uv[None])[0]
    j=int(score.argmax());return float(levels[j]),float(score[j])
def analyse(folder):
    run=Run('all');K=run.K;C=np.load(run.job['calibration']['file'])['C']
    T=np.array(run.job['right_from_left']);K2=np.array(run.job['right_K'])
    rows=[]
    for i in sorted(run.train):
        if i<204 and i not in (84,95,110,121,135,149,163,180,194):continue
        x,y,a,_=close_pose(run,C,i)
        pixel=project(np.array([x,y-.0065,.02675]),C[i],K)
        z,r=stereo_z(run.frame(i),run.frame(i,1),K,C[i],T,K2,pixel)
        rows.append(dict(frame=i,x=x,y=y,yaw=a,z_stereo=z,ncc=r))
    h=np.array([[r[k]for k in ('frame','x','y','z_stereo','ncc')]for r in rows])
    lo=(h[:,0]>=220)&(h[:,0]<=248);hi=(h[:,0]>=303)&(h[:,0]<=313)
    shift=np.median(h[hi,1:3],0)-np.median(h[lo,1:3],0)
    obs=h[(h[:,0]>=220)&(h[:,4]>.7)]
    require(len(obs)>40,'insufficient stereo evidence')
    time=np.array(read('timing.json')['relative_s'])
    f=np.arange(220,314)
    y=gaussian_filter1d(np.interp(f,h[:,0],h[:,2]),2.3)
    v=np.gradient(y,time[f]);a=np.gradient(v,time[f])
    use=v>.08
    e=np.load(folder/'ensemble.npz');p=e['draws'][e['selected'].astype(bool)]
    # Quasi-planar conditional effort. Omits wall contact, hand unloading, pitch and added normal force.
    mu=np.maximum(p[:,4],p[:,5])
    force=p[None,:,0]*(a[use,None]+9.81*mu[None])
    dump('translation.json',dict(rows=rows,xy_shift_m=shift,stationary_windows=[[220,248],[303,313]],
        speed_peak_m_s=v.max(),range_above_threshold=f[use][[0,-1]],stereo_samples=len(obs),
        height_p05_p50_p95_m=np.percentile(obs[:,3],[5,50,95]),assumed_height_m=.02675,
        conditional_median_drive_N_p05_p50_p95=np.percentile(np.median(force,0),[5,50,95]),
        identifiable=False,assumptions='flat slide, fixed normal load mg, no side contact. No target friction update.'))
    print(shift,v.max(),np.percentile(obs[:,3],[5,50,95]),obs.shape)
if __name__=='__main__':analyse(Path(sys.argv[1]))

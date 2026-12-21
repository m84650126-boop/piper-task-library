"""Conditional inverse dynamics. Unobserved external torques remain nuisance inputs."""
from boot import *
from scipy.ndimage import gaussian_filter1d
from video import Run
from initial import fit
def design(q,v,acc,length,thickness):
    return np.stack([(length**2/3+thickness**2/12)*acc+9.81*length*.5*np.cos(q),np.clip(v/.025,-1,1),v],1)
def residual_rank(A,unknown):
    # For unknown independent efforts, each corresponding row lies in the nuisance span.
    rows=A[~np.asarray(unknown,bool)]
    return int(np.linalg.matrix_rank(rows)) if rows.size else 0
def box_distance(x,q,span,length,thick):
    # Coordinates relative to the axis. Opening rotates -y toward +z.
    c=np.cos(q)[None,:,None];s=np.sin(q)[None,:,None]
    u,y,z=np.moveaxis(x,-1,0)
    a=-c*y+s*z;b=s*y+c*z
    excess=np.stack([abs(u)-span/2,abs(a-length/2)-length/2,abs(b)-thick/2],-1)
    return np.linalg.norm(np.maximum(excess,0),axis=-1)
def quant(x):return np.percentile(x,[5,50,95],axis=0)
def infer(folder):
    run=Run('all');cal=np.load(run.job['calibration']['file']);T=cal['T']
    obs=np.load('observed_motion.npz');h=np.load('hands.npz');t=np.array(read('timing.json')['relative_s'])
    require(np.allclose(h['time'],t,atol=.002),'camera and hand time mismatch')
    x,y,yaw,_=fit(run,cal['C'][0])['xy_yaw_angle']
    z=(h['position']-T[:3,3])@T[:3,:3]
    require(np.isnan(z[:,sum(rules['rounds'],[])]).all(),'held hand data')
    fid=obs['frame'];a=obs['angle'];v=obs['velocity']
    c,m=load(folder);W,L,D=2*m.geom('lid').size
    local=(z[:,fid]-[x,y,0])@Rot.from_euler('z',yaw).as_matrix()-[0,.111,.023]
    mm=1000*box_distance(local,a,W,L,D).min(2)
    near=mm.min(0)<=30
    moving=abs(v)>.15
    e=np.load(folder/'ensemble.npz')
    params=e['draws'][e['selected'].astype(bool),1:4]
    assert list(e['keys'][1:4])==['lid_kg','drag_Nm','damping_Nms']
    A=design(a,v,obs['acceleration'],L,D)
    torque=A@params.T
    rms=lambda t:np.sqrt(np.mean(t[moving]**2,0))
    sensitivity={}
    raw=np.deg2rad([i['deg'] for i in read('observation.json')['angle']])
    for sigma in [.85,1.25,2.]:
        q=gaussian_filter1d(raw,sigma);speed=np.gradient(q,t[fid])
        estimate=design(q,speed,np.gradient(speed,t[fid]),L,D)@params.T
        sensitivity[str(sigma)]=quant(rms(estimate))
    # Moving hands are an object-motion cue. They do not give a rigid transformation.
    centres=z[:,:,[4,8,12]].mean(2).mean(0)
    events=[]
    for i in (0,54,72,84,121,163,207,242,280,300,316):
        if i in run.train:events.append(dict(frame=i,t=t[i],tip_pair_midpoint_m=centres[i]))
    np.savez_compressed('inverse.npz',frame=fid,nearest_mm=mm,torque_Nm=quant(torque.T),hand_midpoints=centres)
    dump('inference.json',dict(time_source=read('timing.json')['channel'],samples=len(a),moving=moving.sum(),moving_with_hand_30mm=(moving&near).sum(),
        proximity_sweep={str(i):int(((mm.min(0)<=i)&moving).sum()) for i in (15,30,50,80)},
        hand_min_mm_p05_p50_p95=quant(mm.T),events=events,hand_shift_84_207_m=centres[207]-centres[84],
        rank_if_effort_known=int(np.linalg.matrix_rank(A[moving])),identifiable_rank=residual_rank(A[moving],np.ones(moving.sum(),bool)),
        model='uniform panel, Coulomb plus viscous resistance. Sign positive opening. No confirmed passive interval or effort sensor.',
        screened_prior_samples=len(params),rms_Nm=quant(rms(torque)),peak_abs_Nm=quant(abs(torque[moving]).max(0)),
        equivalent_rim_rms_N=quant(rms(torque)/L),sensitivity_rms_Nm=sensitivity,measured_effort=False,parameter_update=False,
        conditional_quantiles=[.05,.5,.95],scene=sha(folder/'scene.json'),motion=sha('observed_motion.npz')))
if __name__=='__main__':infer(Path(sys.argv[1]))

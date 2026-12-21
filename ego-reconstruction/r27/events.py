"""Reintegrate controls and locate the worst single-contact spike at solver resolution."""
from boot import *
def investigate(out,key):
    c,m=load(out);f=out/f'sim/{key}.npz';s=read(f.with_suffix('.json'))
    require(sha(f)==s['trace'] and sha(out/'scene.json')==s['scene'] and key in ('active','half'),'foreign run')
    z=np.load(f);q=z['q'];cmd=z['cmd'];m.opt.timestep=s['dt']
    d=mj.MjData(m);d.qpos[:]=c['q0'];init(m,d,cmd[0])
    n=round(DT/m.opt.timestep)
    worst=int(z['stats'][:,4].argmax());err=0;log=[];f6=np.zeros(6)
    for k,u in enumerate(cmd[:worst+4]):
        d.ctrl[:]=u
        if k<worst-3:mj.mj_step(m,d,nstep=n)
        else:
            for sub in range(n):
                mj.mj_step(m,d)
                row={'time':d.time,'angle_deg':float(np.rad2deg(d.qpos[-1])),'force_N':0.,'pair':[]}
                for i,contact in enumerate(d.contact):
                    if contact.efc_address<0:continue
                    mj.mj_contactForce(m,d,i,f6)
                    if f6[0]>row['force_N']:
                        row.update(force_N=float(f6[0]),pair=[m.geom(h).name for h in contact.geom])
                log.append(row)
        err=max(err,abs(d.qpos-q[k+1]).max())
    peak=max(log,key=lambda v:v['force_N'])
    require(err<1e-8 and abs(peak['force_N']-z['stats'][:,4].max())<1e-6,'state or force divergence')
    duration=sum(x['force_N']>100 for x in log)*m.opt.timestep*1000
    dump(out/f'event_{key}.json',dict(peak=peak,phase=str(z['phase'][worst]),window_s=len(log)*m.opt.timestep,ms_over_100N=duration,log=log))
    print(key,peak,duration,flush=True)
if __name__=='__main__':
    for key in ('active','half'):investigate(Path(sys.argv[1]),key)

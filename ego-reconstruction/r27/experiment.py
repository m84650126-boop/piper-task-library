"""Fixed policy, fresh integration for every ablation. Never update an object trajectory."""
from trial import *
from simulate import replay
def evaluate(out,name='active',policy=None):
    c,m=load(out)
    q=np.asarray(c['q0'])
    folder=out/'sim';folder.mkdir(exist_ok=True)
    p=policy or read(out/'policy.json')
    if name=='active':
        ref,phase,a=targets(m,q,**p['controller'])
        cmd,effort=commands(m,q,ref,a,lever=p['controller']['lever'])
    else:
        z=np.load(folder/'active.npz');phase=z['phase'];cmd=z['cmd'].copy();ref=z['ref']
        if name=='idle':cmd[:]=cmd[0]
        if name=='left':cmd[:,7:]=cmd[0,7:]
        if name=='decoupled':
            m.geom('lid').contype[0]=0;m.geom('lid').conaffinity[0]=0
        if name=='half':m.opt.timestep/=2
        if name=='resist':m.dof_frictionloss[-1]*=2.
    d=mj.MjData(m);d.qpos[:]=q;mj.mj_forward(m,d)
    overlap=-1000*min(0.,min(d.contact.dist,default=0.))
    z,bad=execute(m,q,cmd)
    stats=summary(z,bad)
    stats['scene']=sha(out/'scene.json');stats['dt']=m.opt.timestep
    stats['initial_overlap_mm']=overlap;stats['duration']=len(cmd)*DT
    stats['actual_limits']=bool(np.all((m.jnt_range[J,0]-1e-6<=z['q'][:,J])&(z['q'][:,J]<=m.jnt_range[J,1]+1e-6)))
    stats['travel_ok']=bool(z['q'][0,-1]==0. and stats['opened']>=rules['opening_min_deg'] and np.max(abs(np.rad2deg(z['q'][-round(rules['release_s']/DT):,-1])))<=rules['closed_max_deg'] and stats['released_N']<.001 and np.min(stats['peak_N'])>.009)
    stats['clean']=bool(stats['speed']<=1.2 and max(bad.values(),default=0.)<=.08 and stats['pen']<=1. and stats['actual_limits'])
    stats['cmd_digest']=__import__('hashlib').sha256(cmd.tobytes()).hexdigest()
    np.savez_compressed(folder/f'{name}.npz',**z,phase=phase,ref=ref)
    stats['trace']=sha(folder/f'{name}.npz')
    dump(folder/f'{name}.json',stats)
    print(name,{k:v for k,v in stats.items() if k not in ('incidents','trace','scene','cmd_digest')},flush=True)
    return stats
if __name__=='__main__':
    out=Path(sys.argv[1])
    for name in sys.argv[2:]: evaluate(out,name)

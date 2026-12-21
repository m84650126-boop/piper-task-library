"""Control-only stepping. No video reader, image track, mocap or object targets."""
from assemble import load
from controller import *
def run(m,q0,ref,forced=None):
    dt=m.opt.timestep;steps=round(DT/dt)
    require(abs(steps*dt-DT)<1e-10,'control period')
    m.opt.enableflags |= int(mj.mjtEnableBit.mjENBL_ENERGY)
    d=mj.MjData(m);d.qpos[:]=q0;mj.mj_forward(m,d)
    tags=np.full(m.ngeom,-1)
    for i in range(m.ngeom):
        b=m.body(m.geom_bodyid[i]).name
        for arm,s in enumerate(sides):
            if b.startswith(s+'_'):tags[i]=arm if b in [s+'_link7',s+'_link8'] else 2
    lid=m.geom('lid').id
    gain=m.actuator_gainprm[U,0]
    lo,hi=np.hstack([np.array(limits[s])for s in sides])
    lo=np.maximum(lo,m.jnt_range[J,0]);hi=np.minimum(hi,m.jnt_range[J,1])
    q=[q0.copy()];v=[d.qvel.copy()];cmd=[];touch=[];stats=[];loads=[];bad={}
    deriv=np.gradient(ref,DT,axis=0)
    overlap=max(0.,-min(d.contact.dist,default=0.)*1e3)
    force=np.zeros(6)
    for t,r in enumerate(ref):
        u=r.copy()
        u[U]+=d.qfrc_bias[J]/gain+.04*deriv[t,U]+.21*(r[U]-d.qpos[J])
        u[U]=np.clip(u[U],lo,hi);u[GRIP]*=.5;u=np.clip(u,*m.actuator_ctrlrange.T)
        if forced is not None:u=forced[t]
        if not t:init(m,d,u)
        d.ctrl[:]=u;cmd.append(u.copy())
        peaks=np.zeros(2);sp=pen=peak=0.;margin=1.
        for _ in range(steps):
            mj.mj_step(m,d)
            if d.warning.number.sum():raise ArithmeticError('solver warning')
            sp=max(sp,abs(d.qvel[J]).max());margin=min(margin,(d.qpos[J]-lo).min(),(hi-d.qpos[J]).min())
            if not d.ncon:continue
            c=d.contact
            pen=max(pen,-c.dist.min()*1e3)
            for i,(a,b) in enumerate(c.geom):
                if c.efc_address[i]<0:continue
                mj.mj_contactForce(m,d,i,force)
                peak=max(peak,force[0])
                if max(tags[a],tags[b])<0:continue
                other=tags[b] if a==lid else tags[a] if b==lid else -1
                if other in (0,1):peaks[other]=max(peaks[other],force[0])
                else:
                    pair=m.geom(a).name+'/'+m.geom(b).name
                    bad[pair]=max(bad.get(pair,0.),force[0])
        q.append(d.qpos.copy());v.append(d.qvel.copy());touch.append(peaks)
        loads.append(d.actuator_force.copy())
        stats.append([sp,margin,pen,peak,*d.energy])
    Z={k:np.array(a) for k,a in dict(q=q,v=v,cmd=cmd,ref=ref,touch=touch,stats=stats,loads=loads).items()}
    require(all(np.isfinite(a).all() for a in Z.values()),'nonfinite')
    a=Z['q'];deg=np.rad2deg(q0[-1]-a[:,-1]);r=Z['stats'];T=Z['touch']
    S=dict(dt=dt,seconds=len(cmd)*DT,peak_speed=r[:,0].max(),margin=r[:,1].min(),overlap_mm=overlap,
        penetration_mm=r[:,2].max(),peak_contact_N=r[:,3].max(),energy_J=[r[:,4:].sum(1).min(),r[:,4:].sum(1).max()],
        bilateral_N=T.max(0),last_N=T[-20:].max(),incidents=bad,chassis_displacement_mm=1000*np.linalg.norm(a[-1,16:19]-a[0,16:19]),
        final_deg=np.rad2deg(a[-1,-1]),close_deg=deg[-1],min_tail_deg=deg[-21:].min(),drift_deg=abs(deg).max(),
        first_contact_s=[float(np.argmax(f>.009)*DT) if max(f)>.009 else None for f in T.T])
    S['effect']=bool(S['min_tail_deg']>=15 and S['last_N']<.001 and min(T.max(0))>.009)
    S['clean']=bool(S['peak_speed']<=1.2 and S['margin']>=-1e-7 and max(bad.values(),default=0.)<=.08)
    return Z,S

def replay(m,z):
    d=mj.MjData(m);d.qpos[:]=z['q'][0];init(m,d,z['cmd'][0])
    error=0.
    for i,u in enumerate(z['cmd']):
        d.ctrl[:]=u;mj.mj_step(m,d,nstep=round(DT/m.opt.timestep))
        require(np.isfinite(d.qpos).all() and not d.warning.number.sum(),'replay')
        error=max(error,abs(d.qpos-z['q'][i+1]).max(),abs(d.qvel-z['v'][i+1]).max())
    return error

def suite(root,out,pilot=False):
    card,m=load(root);q0=np.array(card['q0'])
    out.mkdir(parents=True,exist_ok=False)
    spec=discover(m,q0)
    ref,phase=plan(m,q0,spec)
    outdata=dict(scene=sha(root/'scene.json'),protocol=sha(HERE/'protocol.json'),initial=spec,results={})
    idle=np.repeat(ref[:1],len(ref),axis=0)
    for name in (['both'] if pilot else ['both','idle','left','short','resist','half','quarter','decoupled']):
        path=ref.copy();dt=.0005;cmd=None
        if name=='idle':path=idle
        if name=='left':path[:,7:]=idle[:,7:]
        if name=='short':
            # Reverse early along the original approach using a shorter stroke.
            ids=np.where(phase=='contact')[0]
            a=ids[0];b=ids[-1]+1
            path[a:b]=ref[a]+.27*(ref[a:b]-ref[a])
            end=np.where(phase=='withdraw')[0][0]
            path[b:end]=path[b-1]
            idx=np.where(phase=='withdraw')[0]
            f=np.linspace(0,1,len(idx));path[idx]=path[b-1]+(3*f*f-2*f**3)[:,None]*(ref[idx[-1]]-path[b-1])
        if name in ('half','quarter','resist','decoupled'):cmd=main['cmd']
        if name=='decoupled':
            # Causal ablation only. The main world retains all contacts.
            m.geom('lid').contype[0]=0
            m.geom('lid').conaffinity[0]=0
        if name in ('half','quarter'):dt/=(2 if name=='half' else 4)
        m.opt.timestep=dt
        m.dof_frictionloss[-1]=card['readback']['hinge']*(3 if name=='resist' else 1)
        z,s=run(m,q0,path,cmd)
        s['friction_Nm']=m.dof_frictionloss[-1]
        if name=='both':
            main=z;s['replay']=replay(m,z)
        s['delta_mm']=np.linalg.norm(main['q'][-1,16:19]-z['q'][-1,16:19])*1000
        s['delta_deg']=abs(np.rad2deg(main['q'][-1,-1]-z['q'][-1,-1]))
        np.savez_compressed(out/(name+'.npz'),**z,phase=phase)
        s['hash']=sha(out/(name+'.npz'))
        outdata['results'][name]=s
        dump(out/'run.json',outdata)
        print(name,s['close_deg'],s['bilateral_N'],s['penetration_mm'],s['clean'],list(s['incidents'])[:2],flush=True)
if __name__=='__main__':suite(Path(sys.argv[1]),Path(sys.argv[2]),'--pilot' in sys.argv)

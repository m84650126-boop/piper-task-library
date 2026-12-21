from pinch import *

def execute(m,q,cmd,quick=False):
    d=mj.MjData(m);d.qpos[:]=q
    init(m,d,cmd[0])
    m.opt.enableflags|=int(mj.mjtEnableBit.mjENBL_ENERGY)
    g=m.geom('lid').id
    tag=np.full(m.ngeom,-1)
    for i in range(m.ngeom):
        name=m.body(m.geom_bodyid[i]).name
        for s in (0,1):
            if name.startswith(sides[s]+'_'):tag[i]=s if name in [sides[s]+'_link7',sides[s]+'_link8'] else 2
    out=[q.copy()];v=[d.qvel.copy()];trace=[];bad={};f=np.zeros(6);detail=[]
    substeps=round(DT/m.opt.timestep)
    for k,u in enumerate(cmd):
        d.ctrl[:]=u
        speed=pen=peak=0.;touch=[0.,0.]
        for _ in range(1 if quick else substeps):
            mj.mj_step(m,d,nstep=substeps if quick else 1)
            if d.warning.number.sum():raise ArithmeticError('solver warning')
            speed=max(speed,abs(d.qvel[J]).max())
            if not d.ncon:continue
            c=d.contact
            pen=max(pen,-c.dist.min()*1000)
            for i,(a,b) in enumerate(c.geom):
                if c.efc_address[i]<0:continue
                mj.mj_contactForce(m,d,i,f);peak=max(peak,f[0])
                if tag[a]<0 and tag[b]<0:continue
                side=tag[a] if b==g else tag[b] if a==g else -1
                if side in (0,1):touch[side]=max(touch[side],f[0])
                elif f[0]>.0001:
                    pair=m.geom(a).name+'/'+m.geom(b).name
                    bad[pair]=max(bad.get(pair,0.),float(f[0]))
        out.append(d.qpos.copy());v.append(d.qvel.copy())
        trace.append([*touch,speed,pen,peak,*d.energy]);detail.append([finger(m,d,i) for i in (0,1)])
    return dict(q=np.array(out),v=np.array(v),cmd=cmd,stats=np.array(trace),tips=np.array(detail)),bad
def summary(z,bad):
    q=z['q'];s=z['stats'];deg=np.rad2deg(q[:,-1])
    return dict(opened=deg.max(),closed=deg[-1],peak_N=s[:,:2].max(0),released_N=s[-20:,:2].max(),speed=s[:,2].max(),pen=s[:,3].max(),shift_mm=np.linalg.norm(q[-1,16:19]-q[0,16:19])*1000,incidents=bad)


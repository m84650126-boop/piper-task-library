"""Opposed-edge manipulation for a revolute panel, without object targets or assists."""
from boot import *
from scipy.interpolate import PchipInterpolator
def finger(m,d,s):
    b=d.body(sides[s]+'_link6')
    return b.xpos+b.xmat.reshape(3,3)@np.array([.012,-.006*(1-2*s),.137])
def targets(m,q,lever=.15,theta=84.,depth=.0000,bias=0.,preload=6.,close=True,roll=.48,regrip=(),gap=.002,transfer=False,offset=.008,clearance=0.,slow=1.,arc=98.,pause=.38):
    d=mj.MjData(m);d.qpos[:]=q;mj.mj_forward(m,d)
    origin=d.xanchor[m.joint('hinge').id].copy()
    w,L,h=m.geom('lid').size
    assert abs(q[-1])<1e-10 and lever<2*L
    lo,hi=np.array(limits['left'])
    lo=np.maximum(lo,m.jnt_range[:6,0])+.012;hi=np.minimum(hi,m.jnt_range[:6,1])-.012
    b=d.body('left_link6')
    start=np.array([-1.21,1.7,-.92,.09,1.08,1.15])
    def ik(angle,offset=0.,up=0.):
        a=np.deg2rad(angle)
        x=origin+np.array([-w+depth-offset,lever*np.cos(a),lever*np.sin(a)+bias+up])
        def err(z):
            d.qpos[:6]=z;mj.mj_kinematics(m,d)
            M=b.xmat.reshape(3,3)
            return np.r_[finger(m,d,0)-x,.038*(M[0,1]+roll),.008*(M[0,2]-.18),.0015*(M[1,2]-(.18-.65*np.sin(a)))]
        r=least_squares(err,start,bounds=(lo,hi),max_nfev=90,gtol=1e-10)
        require(np.linalg.norm(r.fun[:3])<.00045,'unreachable '+str((angle,offset,up,r.fun[:3])))
        return r.x
    home=q[:6]
    mount=ik(0,.018,.035)
    pre=ik(0,.016,0)
    grip=ik(0)
    # Equal-and-opposite inward forces. Tangential feedforward uses gravity and drag priors.
    rows=[]
    def add(dt,x,name,ang=0.,load=0.,tangent=0.):
        rows.append((dt,x,name,ang,load,tangent))
    add(.25,home,'settle');add(3.5,mount,'approach')
    add(.8,pre,'align');add(.8,grip,'touch');add(.3,grip,'pinch',0,preload)
    add(.22,grip,'lift',0,preload,1.)
    last=0.
    for end in [*regrip,theta]:
        for a in np.linspace(last,end,1+int(np.ceil((end-last)/3)))[1:]:
            add(.135,ik(a),'open',a,preload,1.)
        if end!=theta:
            add(.19,ik(end),'restage',end,0,0.)
            add(.44,ik(end,.015),'restage',end,0,0.)
            last=end-1.4
            add(.18,ik(last,.015),'restage',last,0,0.)
            add(.50,ik(last),'restage',last,0,0.)
            add(.27,ik(last),'regrip',last,preload,0.)
            add(.21,ik(last),'lift',last,preload,1.)
    add(pause,rows[-1][1],'hold',theta,preload,0.)
    if transfer:
        add(.54,ik(theta,.024),'switch')
        def at(x,y,z,dt,kind):
            point=origin+np.array([x,y,z])
            prev=rows[-1][1]
            def objective(q):
                d.qpos[:6]=q;mj.mj_kinematics(m,d);M=b.xmat.reshape(3,3)
                tip=b.xpos+.1425*M[:,2]
                return np.r_[tip-point,.002*(q-prev),.003*(M[0,2]-.08),.003*(M[1,2]-.12),.003*(M[0,1]+.15)]
            r=least_squares(objective,prev,bounds=(lo,hi),max_nfev=55)
            if np.linalg.norm(r.fun[:3])>.013:print('ik reach',kind,point,r.fun[:3],flush=True)
            add(slow*max(dt,max(abs(r.x-prev))*1.8),r.x,kind)
        at(-w-.046,.157,.1+clearance,.75,'switch')
        at(-w+.022,.154,.103+clearance,.85,'switch')
        for a in np.linspace(54,arc,16):
            t=np.deg2rad(a)
            at(-w+.028,.22*np.cos(t)+.012,.12+.04*(a-54)/44+clearance*(1-.25*(a-54)/44),.146,'advance')
        if clearance:add(.5,rows[-1][1],'open_hold')
        at(-w+.028,.055,.154+clearance*.8,.73,'unseat')
        at(-w-.06,.055,.15+clearance*.8,1.,'sides')
        at(-w-.06,-.117,.182+clearance*.6,1.5,'sides')
        at(-w+.042,-.131,.184+clearance*.6,1.,'sides')
        for a in np.linspace(110,0,38):
            t=np.deg2rad(a)
            length=.147+clearance*np.sin(t)**2
            at(-w+.038,length*np.cos(t)-offset*np.sin(t),length*np.sin(t)+offset*np.cos(t),.165,'press')
        at(-w+.038,.147,.0034,.44,'shut')
        at(-w+.038,.147,.0034,.52,'seat')
        at(-w+.038,.142,.065,.96,'withdraw')
        add(.65,rows[-1][1],'rest')
    elif close:
        for a in np.linspace(theta,0,29)[1:]:
            add(.135,ik(a),'close',a,preload,-1.)
        add(.3,grip,'seat',0,preload,-1.)
        add(.28,grip,'unload')
        add(.54,pre,'release')
        add(.8,mount,'retreat');add(.6,mount,'rest')
    t=np.cumsum([0]+[a[0] for a in rows])
    u=np.arange(0,t[-1],DT)
    mat=PchipInterpolator(t,np.array([np.r_[home,0,0,0]]+[np.r_[q,a,l,g]for _,q,_,a,l,g in rows]))(u)
    ref=np.c_[mat[:,:6],np.full(len(u),gap),mat[:,:6]*np.array([-1,1,1,-1,1,-1]),np.full(len(u),gap)]
    phase=np.array([rows[min(len(rows)-1,np.searchsorted(t[1:],v))][2]for v in u])
    return ref,phase,mat[:,6:]

def commands(m,q,ref,a,lever=.15,comp=.9):
    d=mj.MjData(m);d.qpos[:]=q
    vel=np.gradient(ref,DT,axis=0)
    K=m.actuator_gainprm[U,0];B=-m.actuator_biasprm[U,2]
    act=ref.copy();jac=np.zeros((3,m.nv));wrench=np.zeros((len(a),2,3))
    for i,(ang,load,mode) in enumerate(a):
        d.qpos[J]=ref[i,U];d.qvel[J]=vel[i,U]
        # Only robot kinematics and bias are used to compute joint commands.
        mj.mj_kinematics(m,d);mj.mj_comPos(m,d);mj.mj_comVel(m,d);mj.mj_rne(m,d,0,d.qfrc_bias)
        tau=d.qfrc_bias[J]+m.dof_damping[J]*vel[i,U]+m.dof_frictionloss[J]*np.tanh(vel[i,U]/.01)
        t=np.deg2rad(ang)
        grav=m.body('display').mass[0]*9.81*m.geom('lid').size[1]*np.cos(t)
        tangential=comp*(mode*m.dof_frictionloss[-1]+abs(mode)*grav)/(2*lever)
        for s in range(2):
            mj.mj_jac(m,d,jac,None,finger(m,d,s),m.body(sides[s]+'_link6').id)
            force=np.array([load*(1-2*s),-tangential*np.sin(t),tangential*np.cos(t)])
            wrench[i,s]=force
            tau+=jac[:,J].T@force
        act[i,U]+=(B*vel[i,U]+tau)/K
    for j in U:
        act[:,j]=np.interp(np.arange(len(a))+m.actuator_delay[j]/DT,np.arange(len(a)),act[:,j])
    return np.clip(act,*m.actuator_ctrlrange.T),wrench

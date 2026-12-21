"""Newton Featherstone reduced one-axis validation. No tracking of the measured response."""
import math
import numpy as np
import warp as wp
wp.config.quiet=True
import newton as nt
from review import need
def forward(r,p,t,initial,load,normal):
    wp.init()
    wp.set_device('cpu')
    hinge=r['model']=='hinge'
    b=nt.ModelBuilder(gravity=(0.,0.,0.))
    I=float(p[0]) if hinge else .01
    m=1. if hinge else float(p[0])
    x=b.add_link(mass=m,inertia=wp.mat33(I,0.,0.,0.,I,0.,0.,0.,I),com=wp.vec3(),lock_inertia=True)
    make=b.add_joint_revolute if hinge else b.add_joint_prismatic
    joint=make(parent=-1,child=x,axis=wp.vec3(1.,0.,0.),armature=0.)
    b.add_articulation([joint])
    b.joint_q[0]=float(initial[0])
    b.joint_qd[0]=float(initial[1])
    model=b.finalize(device='cpu')
    applied=float(model.body_inertia.numpy()[0,0,0]) if hinge else float(model.body_mass.numpy()[0])
    need(math.isclose(applied,p[0],rel_tol=1e-5),'Newton parameter readback')
    solver=nt.solvers.SolverFeatherstone(model)
    s,n=model.state(),model.state()
    ctrl=model.control()
    nt.eval_fk(model,model.joint_q,model.joint_qd,s)
    history=[initial.copy()]
    u=np.zeros(1,'f')
    for i,period in enumerate(np.diff(t)):
        count=max(1,math.ceil(period/.001));dt=period/count
        for j in range(count):
            mix=(j+.5)/count
            q=float(s.joint_q.numpy()[0]);v=float(s.joint_qd.numpy()[0])
            effort=load[i]*(1-mix)+load[i+1]*mix-p[-1]*v
            if hinge:
                effort-=p[1]*(math.sin(q)if r['phase']=='down'else math.cos(q))
                dry=p[2]
            else:dry=p[1]*(normal[i]*(1-mix)+normal[i+1]*mix)
            u[0]=effort-dry*max(-1,min(1,v/.025))
            s.clear_forces();ctrl.joint_f.assign(u)
            solver.step(s,n,ctrl,None,dt);s,n=n,s
        history.append([float(s.joint_q.numpy()[0]),float(s.joint_qd.numpy()[0])])
    result=np.asarray(history)
    need(np.isfinite(result).all(),'Newton integration')
    return result

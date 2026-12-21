"""Isolated Newton XPBD / VBD hanging swatch test on the exported rest mesh. No scene release."""
from pathlib import Path
import numpy as np,sys
import warp as wp,newton as nt
from review import sha,need,save
def run(x,triangles,count,solver_name,iterations):
    b=nt.ModelBuilder(gravity=(0.,0.,-9.81))
    b.add_cloth_mesh(pos=wp.vec3(),rot=wp.quat_identity(),scale=1.,vel=wp.vec3(),
        vertices=[wp.vec3(*v.tolist())for v in x],indices=triangles.ravel().tolist(),
        density=.36,edge_ke=.04,edge_kd=.002,tri_ke=500.,tri_ka=500.,tri_kd=.001,
        add_springs=(solver_name=='xpbd'),spring_ke=500.,spring_kd=.01,particle_radius=.001)
    pins=np.where(x[:,1]>x[:,1].max()-.009)[0]
    for i in pins:b.particle_flags[int(i)]=0
    if solver_name=='vbd':b.color(include_bending=True)
    m=b.finalize(device='cpu');s=m.state();n=m.state()
    solver=nt.solvers.SolverXPBD(m,iterations=iterations) if solver_name=='xpbd' else nt.solvers.SolverVBD(m,iterations=iterations,particle_enable_self_contact=False)
    control=m.control()
    edges=np.vstack([triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[2,0]]])
    length=lambda v:np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
    rest=length(x)
    peak=0.
    for _ in range(count):
        s.clear_forces();solver.step(s,n,control,None,.10/count);s,n=n,s
        v=s.particle_q.numpy()
        need(np.isfinite(v).all(),'nonfinite cloth')
        peak=max(peak,float((length(v)/rest-1).max()))
    return v.copy(),dict(steps=count,pinned=len(pins),peak_strain=peak,max_drop_m=float((x[:,2]-v[:,2]).max()),
        pin_motion_m=float(np.linalg.norm(x[pins]-v[pins],axis=1).max()))
def main(asset,file,out,solver_name='vbd',steps=60,iterations=5):
    steps=int(steps);iterations=int(iterations)
    need(steps>=1 and iterations>=1,'resolution')
    need(solver_name in ('xpbd','vbd'),'solver')
    wp.init();wp.set_device('cpu')
    data=np.load(file)
    need(sha(asset)==str(data['source']),'asset drift')
    x=data['xyz'];tri=data['faces']
    a,first=run(x,tri,steps,solver_name,iterations);b,second=run(x,tri,steps*2,solver_name,iterations)
    np.savez_compressed(out.with_suffix('.npz'),rest=x,triangles=tri,coarse=a,fine=b)
    save(out,dict(solver=solver_name,iterations=iterations,asset=sha(asset),rest=sha(file),vertices=len(x),triangles=len(tri),coarse=first,fine=second,
        max_delta_mm=float(1000*np.linalg.norm(a-b,axis=1).max()),time_s=.1,scene_pass=False,
        limits='Trial coefficients only. The isolated pinned sheet has no table, interlayer or self-contact.'))
if __name__=='__main__':main(*map(Path,sys.argv[1:4]),*sys.argv[4:])

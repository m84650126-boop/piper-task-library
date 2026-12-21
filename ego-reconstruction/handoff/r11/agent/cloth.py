"""XPBD reduced textile test using scene coordinates and imported static surfaces."""
from pathlib import Path
import json,numpy as np,warp as wp,newton
wp.init();wp.set_device('cpu')
d=Path('results/blanket/release');spec=json.loads((d/'spec.json').read_text());shell=next(a for a in spec['shapes']if a['root']=='Throw')
nx,ny=spec['bodies']['Throw']['grid'];points=np.asarray(shell['V']).reshape(ny+1,nx+1,3)[::4,::4];w=points.shape[1];h=points.shape[0];X=points.reshape(-1,3).astype('f')
pairs=[];diag=[]
for j in range(h):
 for i in range(w):
  for dx,dy in [(1,0),(0,1),(1,1),(-1,1),(2,0),(0,2)]:
   if 0<=i+dx<w and j+dy<h:
    a=i+j*w;b=a+dx+dy*w
    pairs.append((a,b));diag.append(max(abs(dx),dy)>1)
ij=np.array(pairs);idx=np.arange(len(X)).reshape(h,w);pins=idx[:2,5:9].ravel();mass=.47/len(X)
def test(hz):
 b=newton.ModelBuilder()
 b.add_usd(str(d/'start.usdc'),load_visual_shapes=False,load_static_visual_shapes=False)
 for i,p in enumerate(X):
  b.add_particle(wp.vec3(*p),wp.vec3(),mass=mass,radius=.006)
 for (a,c),bend in zip(pairs,diag):b.add_spring(a,c,ke=2.4 if bend else 82.,kd=.008,control=0.)
 m=b.finalize(device='cpu');m.soft_contact_ke=20000.;m.soft_contact_kd=90.;m.soft_contact_mu=.43
 solver=newton.solvers.SolverXPBD(m,iterations=8);pipe=newton.CollisionPipeline(m,include_static_kinematic_pairs=False);ctrl=m.control();contacts=pipe.contacts()
 s=m.state();n=m.state();tr=[];forces=[];counts=[]
 for j in range(int(hz*1.5)+1):
  t=j/hz;x=s.particle_q.numpy().copy();v=s.particle_qd.numpy().copy()
  assert np.isfinite(x).all() and np.isfinite(v).all();tr.append(x);s.clear_forces()
  if j%(hz//120)==0:
   f=np.zeros_like(x)
   if .15<=t<.89:
    target=X[pins]+np.array([.012,.035,.133])*(.5-.5*np.cos(np.pi*np.clip((t-.15)/.46,0,1)))
    f[pins]=mass*np.clip(1800*(target-x[pins])-74*v[pins]+[0,0,9.81],-140,140)
  s.particle_f.numpy()[:]=f;forces.append(f[pins]);pipe.collide(s,contacts);counts.append(int(contacts.soft_contact_count.numpy()[0]))
  if j<hz*1.5:solver.step(s,n,ctrl,contacts,1/hz);s,n=n,s
 tr=np.array(tr);peak=(tr[:,:,2]-tr[:1,:,2]).mean(axis=0)
 dz=(tr[:,:,2]-tr[:1,:,2]);dh=dz[:,pins].mean(1)-dz[:,idx[-1]].mean(1)
 def length(p):return np.linalg.norm(p[...,ij[:,1],:]-p[...,ij[:,0],:],axis=-1)
 strain=length(tr)/length(X)-1;stretch=float(strain[:,~np.asarray(diag)].max());pen=max(0.,(.48-float(tr[:,:,2].min()))*1e3);lift=float(dh.max()*1000)
 lengthchange=length(tr)[-1]/length(X)
 r=dict(hz=hz,duration=1.5,control_hz=120,particles=m.particle_count,shapes=m.shape_count,springs=m.spring_count,kg=float(m.particle_mass.numpy().sum()),peak_contacts=max(counts),lift_mm=lift,tension=stretch,all_max_strain=float(strain.max()),penetration_mm=pen,min_z=float(tr[:,:,2].min()),end_mean_z=float(tr[-1,:,2].mean()),residual_height_mm=float(dh[-1]*1000),passed=bool(lift>20 and stretch<.25 and pen<10 and max(counts)>0))
 np.savez_compressed(d/f'trace{hz}.npz',positions=tr,forces=forces,vertices=X,edges=ij,flexion=diag,pins=pins,contacts=counts,grid=[h,w]);print('RESULT',r);return r
r=[test(i)for i in [480,960]]
(d/'tests.json').write_text(json.dumps(dict(backend=newton.__version__,warp=wp.__version__,device='cpu',solver='XPBD',iterations=8,tests=r),indent=2))

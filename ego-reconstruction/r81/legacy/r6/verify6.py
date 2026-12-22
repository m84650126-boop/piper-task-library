"""Only numerical rigid-body tests. Direct force, no gripper or kinematic pose writes."""
import os,sys,json,numpy as np,newton,warp as wp
from pathlib import Path
wp.init();wp.set_device('cpu')
d=Path('results')/sys.argv[1];pp=json.loads((d/'physics.json').read_text());out={}
dt=1/480
for state in ['start','end']:
 b=newton.ModelBuilder();b.add_usd(str(d/(state+'.usdc')),load_visual_shapes=False,load_static_visual_shapes=False)
 labels=['B%02d'%i for i in range(1,12)]
 ids=[b.body_label.index('/World/'+k) for k in labels];assert len(b.body_label)==11
 b.shape_gap[:]=[.00008]*len(b.shape_gap);b.shape_material_mu[:]=[pp['mu_d']]*len(b.shape_material_mu)
 m=b.finalize(device='cpu');mass=m.body_mass.numpy()
 assert np.allclose(mass,pp['mass_kg']) and np.linalg.eigvalsh(m.body_inertia.numpy()).min()>0
 sol=newton.solvers.SolverXPBD(m,iterations=10);pipe=newton.CollisionPipeline(m,include_static_kinematic_pairs=False);ctrl=m.control();shape=m.shape_body.numpy()
 result={};traces={}
 for k in ['rest']+labels:
  s,n=m.state(),m.state();newton.eval_fk(m,m.joint_q,m.joint_qd,s);contacts=pipe.contacts()
  trace=[];counts=np.zeros(11);force=[];N=480 if k=='rest' else 600
  for t in range(N+1):
   pos=s.body_q.numpy().copy();vel=s.body_qd.numpy()
   assert np.isfinite(pos).all() and np.isfinite(vel).all()
   trace.append(pos[ids]);s.clear_forces();f=np.zeros(3)
   if k!='rest' and .15<=t*dt<.79:
    j=labels.index(k);idx=ids[j]
    goal=trace[0][j,:3].astype(float);goal[2]+=.045*np.clip((t*dt-.15)/.34,0,1)
    f=mass[idx]*np.clip(1024*(goal-pos[idx,:3])-64*vel[idx,:3]+[0,0,9.81],-18,18)
    s.body_f.numpy()[idx,:3]=f
   force.append(f);pipe.collide(s,contacts)
   if k=='rest':
    nc=int(contacts.rigid_contact_count.numpy()[0])
    pairs=np.column_stack([shape[c.numpy()[:nc]] for c in (contacts.rigid_contact_shape0,contacts.rigid_contact_shape1)])
    for j,idx in enumerate(ids):counts[j]+=np.any((pairs==idx).any(1)&(pairs==-1).any(1))
   if t<N:sol.step(s,n,ctrl,contacts,dt);s,n=n,s
  trace=np.array(trace);traces[k]=trace;traces[k+'_F']=np.array(force);dx=(trace[:,:,:3]-trace[:1,:,:3])*1000
  drift=np.linalg.norm(dx,axis=-1).max(0)
  if k=='rest':
   result[k]=dict(drift_mm=drift.tolist(),max_mm=float(max(drift)),static_contact_steps=counts.tolist(),passed=bool(max(drift)<8 and min(counts)>0))
  else:
   rise=float(dx[:,j,2].max());drop=float(abs(dx[-1,j,2]));other=float(np.delete(drift,j).max())
   result[k]=dict(rise_mm=rise,final_dz_mm=drop,peak_N=float(np.linalg.norm(force,axis=1).max()),neighbor_mm=other,passed=bool(rise>35 and drop<8 and other<8))
  print(state,k,result[k])
 np.savez_compressed(d/(state+'_traces.npz'),**traces)
 out[state]=result
(d/'tests.json').write_text(json.dumps(dict(hz=480,nominal=out,all_pass=all(x['passed'] for s in out.values() for x in s.values())),indent=2))

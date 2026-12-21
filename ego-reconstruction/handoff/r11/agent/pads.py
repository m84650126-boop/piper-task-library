import sys,os,json,numpy as np,newton,warp as wp
from pathlib import Path
wp.init();wp.set_device('cpu');stage='release'
for key in ['shelf']:
 d=Path('results')/key/stage;pp=json.loads((d/'physics.json').read_text());labels=list(pp['bodies']);out={};allok=True
 for state in ['start','end']:
  b=newton.ModelBuilder();b.add_usd(str(d/(state+('_sim.usdc' if (d/(state+'_sim.usdc')).exists() else '.usdc'))),load_visual_shapes=False,load_static_visual_shapes=False)
  ids=[b.body_label.index('/World/'+k) for k in labels];assert len(b.body_label)==len(labels)
  b.shape_gap[:]=[.00008]*len(b.shape_gap);b.shape_material_mu[:]=[pp['mu_d']]*len(b.shape_material_mu)
  m=b.finalize(device='cpu');mass=m.body_mass.numpy()
  assert np.allclose(mass[ids],[pp['bodies'][k]['mass'] for k in labels]) and np.linalg.eigvalsh(m.body_inertia.numpy()).min()>0
  sol=newton.solvers.SolverXPBD(m,iterations=16);pipe=newton.CollisionPipeline(m,include_static_kinematic_pairs=False);ctrl=m.control();shape=m.shape_body.numpy()
  result=dict(mass=mass[ids].tolist(),inertia=m.body_inertia.numpy()[ids].tolist(),shapes=len(shape),mu=m.shape_material_mu.numpy().tolist(),labels=labels);traces={}
  for test,hz in [('rest',240),('rest',480)]+([('lift',480)] if state=='start' else []):
   s,n=m.state(),m.state();newton.eval_fk(m,m.joint_q,m.joint_qd,s);contacts=pipe.contacts();dt=1/hz
   trace=[];force=[];counts=[];N=hz;name=test+str(hz)
   for t in range(N+1):
    pos=s.body_q.numpy().copy();vel=s.body_qd.numpy()
    assert np.isfinite(pos).all() and np.isfinite(vel).all()
    trace.append(pos[ids]);s.clear_forces();f=np.zeros(3)
    j=labels.index('Pad4')
    if test=='lift' and t%(hz//120)==0 and .15<=t*dt<.79:
     idx=ids[j];goal=trace[0][j,:3].astype(float);goal[2]+=.045*np.clip((t*dt-.15)/.34,0,1)
     f=mass[idx]*np.clip(1024*(goal-pos[idx,:3])-64*vel[idx,:3]+[0,0,9.81],-18,18)
     held=f.copy()
    if test=='lift' and .15<=t*dt<.79:
     f=held;s.body_f.numpy()[ids[j],:3]=f
    force.append(f);pipe.collide(s,contacts);counts.append(int(contacts.rigid_contact_count.numpy()[0]))
    if t<N:sol.step(s,n,ctrl,contacts,dt);s,n=n,s
   tr=np.array(trace);traces[name]=tr;traces[name+'_F']=np.array(force);dx=(tr[:,:,:3]-tr[:1,:,:3])*1000
   drift=np.linalg.norm(dx,axis=-1).max(0);ang=np.rad2deg(2*np.arccos(np.clip(abs((tr[:,:,3:]*tr[:1,:,3:]).sum(-1)),0,1))).max(0)
   if test=='rest':
    orient=ang
    r=dict(drift_mm=drift.tolist(),max_mm=float(max(drift)),angle_deg=ang.tolist(),max_contacts=max(counts),passed=bool(max(drift)<=8 and max(orient)<90))
   else:
    rise=float(dx[:,j,2].max());drop=float(abs(dx[-1,j,2]));other=float(np.delete(drift,j).max())
    r=dict(body=labels[j],rise_mm=rise,final_dz_mm=drop,peak_N=float(np.linalg.norm(force,axis=1).max()),neighbor_mm=other,passed=bool(rise>35 and drop<12 and other<8))
   result[name]=r;allok&=r['passed'];print('TEST',key,state,name,r['passed'],drift.round(2),ang.round(1))
  np.savez_compressed(d/(state+'_traces.npz'),**traces)
  out[state]=result
 (d/'tests.json').write_text(json.dumps(dict(backend=newton.__version__,warp=wp.__version__,solver='XPBD',iterations=16,device='cpu',nominal=out,all_pass=bool(allok)),indent=2))

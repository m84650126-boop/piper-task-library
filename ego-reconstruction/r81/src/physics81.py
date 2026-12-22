"""Compose guide colliders and explicit mass properties in OpenUSD. Run a passive and forced Newton experiment."""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
from pxr import Usd, UsdGeom as G, UsdPhysics as B, Gf
from scipy.spatial.transform import Rotation
import newton,warp as wp
q=json.loads(Path('world.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
wp.init();wp.set_device('cpu')
dest=Path('physics.usdc').resolve()
st=Usd.Stage.CreateNew(str(dest));G.SetStageMetersPerUnit(st,1);G.SetStageUpAxis(st,'Z');B.SetStageKilogramsPerUnit(st,1)
st.SetDefaultPrim(G.Xform.Define(st,'/World').GetPrim());G.Xform.Define(st,'/World/Room')
scene=B.Scene.Define(st,'/World/Gravity');scene.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1));scene.CreateGravityMagnitudeAttr(9.81)
def locate(o,pt,a,pitch=0):
 t=G.Xformable(o);t.AddTranslateOp().Set(Gf.Vec3d(*pt))
 x,y,z,w=Rotation.from_euler('ZY',[a,pitch]).as_quat();t.AddOrientOp(G.XformOp.PrecisionDouble).Set(Gf.Quatd(w,x,y,z))
for n,v in q['bodies'].items():
 body=G.Xform.Define(st,'/World/'+n);locate(body,v['position'],v['angle'])
 B.RigidBodyAPI.Apply(body.GetPrim()).CreateRigidBodyEnabledAttr(True)
 shapes=[p for p in q['contacts']if p['body']==n]
 # Bounds-based inertial prior. No fitted force coefficients.
 if shapes[0]['kind']=='cylinder':x=y=2*shapes[0]['size'][0];z=shapes[0]['size'][1]
 elif len(shapes)==1:x,y,z=shapes[0]['size']
 else:x=y=2*max(p['position'][0]for p in shapes);z=shapes[0]['size'][2]+.003
 m=v['mass'];t=B.MassAPI.Apply(body.GetPrim());t.CreateMassAttr(m)
 t.CreateDiagonalInertiaAttr(Gf.Vec3f(m*(y*y+z*z)/12,m*(x*x+z*z)/12,m*(x*x+y*y)/12))
 t.CreateCenterOfMassAttr(Gf.Vec3f(0,0,z/2));t.CreatePrincipalAxesAttr(Gf.Quatf(1,0,0,0))
for i,v in enumerate(q['contacts']):
 path='/World/'+(v['body']or 'Room')+'/proxy_'+str(i)
 if v['kind']=='cylinder':
  a=G.Cylinder.Define(st,path);r,h=v['size'];a.CreateRadiusAttr(r);a.CreateHeightAttr(h);a.CreateAxisAttr('Z')
 else:a=G.Cube.Define(st,path);a.CreateSizeAttr(1)
 locate(a,v['position'],v['angle'],v['pitch'])
 if v['kind']=='box':a.AddScaleOp().Set(Gf.Vec3f(*v['size']))
 B.CollisionAPI.Apply(a.GetPrim()).CreateCollisionEnabledAttr(True)
st.GetRootLayer().Save()
b=newton.ModelBuilder();b.add_usd(str(dest),load_visual_shapes=False,load_static_visual_shapes=False)
labels=list(q['bodies'])
ids=[b.body_label.index('/World/'+n) for n in labels];assert len(labels)==len(b.body_label)
b.shape_material_mu[:]=[.37]*len(b.shape_material_mu);b.shape_gap[:]=[.00008]*len(b.shape_gap)
m=b.finalize(device='cpu');mass=m.body_mass.numpy();assert np.allclose(mass[ids],[q['bodies'][k]['mass']for k in labels])
assert np.linalg.eigvalsh(m.body_inertia.numpy()).min()>0
solver=newton.solvers.SolverXPBD(m,iterations=16);pipe=newton.CollisionPipeline(m,include_static_kinematic_pairs=False);ctrl=m.control()
report=dict(world=sha('world.json'),usd=sha(dest),labels=labels,mass=mass[ids].tolist(),inertia=m.body_inertia.numpy()[ids].tolist(),mu=m.shape_material_mu.numpy().tolist(),backend=newton.__version__,warp=wp.__version__,tests={},inputs='unmeasured engineering priors',solver='Newton XPBD 16',hardware='CPU')
archive={}
for name,hz in [('rest240',240),('rest480',480)]+[(n,480) for n in labels]:
 s,nxt=m.state(),m.state();newton.eval_fk(m,m.joint_q,m.joint_qd,s);contact=pipe.contacts()
 tr=[];forces=[];j=labels.index(name) if name in labels else -1
 for i in range(hz+1):
  pos=s.body_q.numpy().copy();vel=s.body_qd.numpy()
  assert np.isfinite(pos).all()and np.isfinite(vel).all()
  tr.append(pos[ids]);s.clear_forces();force=np.zeros(3)
  if j>=0 and .15<=i/hz<.79:
   idx=ids[j];goal=tr[0][j,:3].astype(float);goal[2]+=.045*np.clip((i/hz-.15)/.34,0,1)
   force=mass[idx]*np.clip(1024*(goal-pos[idx,:3])-64*vel[idx,:3]+[0,0,9.81],-18,18)
   s.body_f.numpy()[idx,:3]=force
  forces.append(force);pipe.collide(s,contact)
  if i<hz:solver.step(s,nxt,ctrl,contact,1/hz);s,nxt=nxt,s
 tr=np.asarray(tr);dx=(tr[:,:,:3]-tr[:1,:,:3])*1000
 angles=np.rad2deg(2*np.arccos(np.clip(abs((tr[:,:,3:]*tr[:1,:,3:]).sum(-1)),0,1))).max(0)
 drift=np.linalg.norm(dx,axis=-1).max(0)
 result={'drift_mm':drift.tolist(),'angle_deg':angles.tolist()}
 if j<0:ok=bool(drift.max()<=8 and angles.max()<90)
 else:
  dz=dx[:,j,2];result.update(rise_mm=float(dz.max()),final_mm=float(abs(dz[-1])),neighbor_mm=float(np.delete(drift,j).max()))
  ok=bool(dz.max()>35 and abs(dz[-1])<8 and result['neighbor_mm']<8)
  if name in ['Sponge_2','Vessel_2']:
   peak=tr[dz.argmax()];report['peak']={label:row[[0,1,2,6,3,4,5]].tolist() for label,row in zip(labels,peak)}
   report['peak_source']=[name,int(dz.argmax())]
 result['ok']=ok;archive[name]=tr;archive[name+'_force']=np.asarray(forces);report['tests'][name]=result;print(name,ok,drift.round(3))
np.savez_compressed('traces.npz',**archive)
report.update(all_pass=all(x['ok'] for x in report['tests'].values()),trace=sha('traces.npz'))
Path('state.json').write_text(json.dumps(report,indent=2,allow_nan=False))

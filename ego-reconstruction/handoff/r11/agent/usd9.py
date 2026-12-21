"""Build portable OpenUSD from evaluated Blender topology, preserving UVs and separate guide colliders."""
from stereo import *
D=A/"results"/sys.argv[2]
from pxr import Usd,UsdGeom as G,UsdPhysics as B,UsdShade as S,Gf,Sdf,Vt
import sys
d=D/sys.argv[1];plan=read(d/'spec.json');geo=read(d/'geometry.json') if (d/'geometry.json').exists() else {'geo':{},'mats':{}}
V=Sdf.ValueTypeNames
def place(prim,xyz,M=None):
 ob=G.Xformable(prim);ob.AddTranslateOp().Set(Gf.Vec3d(*xyz))
 if M is not None:
  x,y,z,w=Rotation.from_matrix(M).as_quat()
  ob.AddOrientOp(G.XformOp.PrecisionDouble).Set(Gf.Quatd(w,x,y,z))
def material(k,info):
 p='/World/Looks/'+k;m=S.Material.Define(st,p)
 f=S.Shader.Define(st,p+'/surface');f.CreateIdAttr('UsdPreviewSurface')
 m.CreateSurfaceOutput().ConnectToSource(f.ConnectableAPI(),'surface')
 c=f.CreateInput('diffuseColor',V.Color3f);c.Set(Gf.Vec3f(*info['rgb']));f.CreateInput('roughness',V.Float).Set(info['rough'])
 if info.get('alpha',1)<1:f.CreateInput('opacity',V.Float).Set(float(info['alpha']))
 if info['image']:
  t=S.Shader.Define(st,p+'/texture');t.CreateIdAttr('UsdUVTexture')
  t.CreateInput('file',V.Asset).Set(Sdf.AssetPath('./textures/'+info['image']))
  t.CreateInput('sourceColorSpace',V.Token).Set('sRGB')
  u=S.Shader.Define(st,p+'/coords');u.CreateIdAttr('UsdPrimvarReader_float2')
  u.CreateInput('varname',V.String).Set('st');u.CreateOutput('result',V.Float2)
  t.CreateInput('st',V.Float2).ConnectToSource(u.ConnectableAPI(),'result')
  t.CreateOutput('rgb',V.Float3);c.ConnectToSource(t.ConnectableAPI(),'rgb')
 return m
def collision(path,xyz,dim,M=None):
 if len(dim)==3:
  c=G.Cube.Define(st,path);c.CreateSizeAttr(1.);place(c,xyz,M);c.AddScaleOp().Set(Gf.Vec3f(*dim))
 elif len(dim)==1:
  c=G.Sphere.Define(st,path);c.CreateRadiusAttr(dim[0]);place(c,xyz)
 else:
  c=G.Cylinder.Define(st,path);c.CreateRadiusAttr(dim[0]);c.CreateHeightAttr(dim[1]);c.CreateAxisAttr('Z');place(c,xyz)
 c.CreatePurposeAttr('guide');c.CreateVisibilityAttr('invisible');u=c.GetPrim()
 B.CollisionAPI.Apply(u).CreateCollisionEnabledAttr(True)
 S.MaterialBindingAPI.Apply(u).Bind(contact,materialPurpose='physics')
for state,entries in plan['poses'].items():
 geo=read(d/f'geometry_{state}.json')
 path=str(d/(state+'.usdc'));st=Usd.Stage.CreateNew(path)
 G.SetStageMetersPerUnit(st,1);G.SetStageUpAxis(st,G.Tokens.z);B.SetStageKilogramsPerUnit(st,1)
 w=G.Xform.Define(st,'/World');st.SetDefaultPrim(w.GetPrim())
 sim=B.Scene.Define(st,'/World/Physics');sim.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1));sim.CreateGravityMagnitudeAttr(9.81)
 G.Scope.Define(st,'/World/Looks');mats={k:material(k,v) for k,v in geo['mats'].items()}
 contact=S.Material.Define(st,'/World/Looks/Contact');m=B.MaterialAPI.Apply(contact.GetPrim())
 m.CreateStaticFrictionAttr(.46);m.CreateDynamicFrictionAttr(.37);m.CreateRestitutionAttr(.04)
 G.Xform.Define(st,'/World/Room')
 for k,v in entries.items():
  p='/World/'+k;root=G.Xform.Define(st,p);place(root,v['xyz'],v['R'])
  if k=='Throw':
   root.GetPrim().CreateAttribute('ego:solver',V.String).Set('See cloth.py for mass and stretch constraints')
   continue
  if k in plan.get('joints',{}):
   cfg=plan['joints'][k];joint=B.RevoluteJoint.Define(st,'/World/'+k+'Axis')
   joint.CreateBody1Rel().SetTargets([Sdf.Path(p)])
   joint.CreateAxisAttr('Z');joint.CreateLowerLimitAttr(cfg['range_deg'][0]);joint.CreateUpperLimitAttr(cfg['range_deg'][1])
   joint.CreateLocalPos0Attr(Gf.Vec3f(*cfg['pivot']));joint.CreateLocalPos1Attr(Gf.Vec3f(0,0,0))
   joint.CreateLocalRot0Attr(Gf.Quatf(1,0,0,0));joint.CreateLocalRot1Attr(Gf.Quatf(1,0,0,0))
  B.RigidBodyAPI.Apply(root.GetPrim()).CreateRigidBodyEnabledAttr(True)
  a=plan['bodies'][k];mass=a['mass'];x,y,z=a['dim']
  inertia=[mass*(y*y+z*z)/12,mass*(x*x+z*z)/12,mass*(x*x+y*y)/12]
  m=B.MassAPI.Apply(root.GetPrim());m.CreateMassAttr(mass);m.CreateDiagonalInertiaAttr(Gf.Vec3f(*inertia))
  m.CreateCenterOfMassAttr(Gf.Vec3f(*a['com']));m.CreatePrincipalAxesAttr(Gf.Quatf(1,0,0,0))
 for j,b in enumerate(plan['collision']):
  collision('/World/'+b['root']+'/proxy'+str(j),b['xyz'],b['size'],b['R'])
 for k,a in geo['geo'].items():
  m=G.Mesh.Define(st,'/World/'+a['root']+'/'+k);pts=np.array(a['points'],'f');tri=np.array(a['tri'],'i')
  m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts));m.CreateFaceVertexCountsAttr([3]*len(tri));m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(tri.ravel()))
  m.CreateSubdivisionSchemeAttr('none');m.CreateExtentAttr([Gf.Vec3f(*map(float,xyz)) for xyz in [pts.min(0),pts.max(0)]])
  if a['uv']:G.PrimvarsAPI(m).CreatePrimvar('st',V.TexCoord2fArray,'faceVarying').Set(Vt.Vec2fArray.FromNumpy(np.array(a['uv'],'f')))
  sl=np.array(a['slots']);api=S.MaterialBindingAPI.Apply(m.GetPrim())
  for j in np.unique(sl):
   target=api if len(set(sl))==1 else S.MaterialBindingAPI.Apply(api.CreateMaterialBindSubset('slot_%d'%j,np.where(sl==j)[0].tolist()).GetPrim())
   target.Bind(mats[a['materials'][j]])
 st.GetRootLayer().Save()
 check=Usd.Stage.Open(path)
 print(state,{t:sum(a.GetTypeName()==t for a in check.Traverse()) for t in ['Mesh','Cylinder','Cube']})
 assert sum(a.HasAPI(B.RigidBodyAPI) for a in check.Traverse())==len(entries)-int('Throw' in entries)
 assert all(a.GetAttribute('inputs:file').Get().resolvedPath for a in check.Traverse() if a.HasAttribute('inputs:file'))
save(d/'physics.json',dict(bodies=plan['bodies'],mu_s=.46,mu_d=.37,bounce=.04,source='Engineering priors, unmeasured. Inertia by shape. Rigid guide shapes only. Throw is a deformable shell via cloth.py, not a rigid body.'))

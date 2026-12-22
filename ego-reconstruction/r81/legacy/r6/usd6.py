"""Build portable OpenUSD from evaluated Blender topology, preserving UVs and separate guide colliders."""
from common import *
from pxr import Usd,UsdGeom as G,UsdPhysics as B,UsdShade as S,Gf,Sdf,Vt
import sys
d=D/sys.argv[1];plan=read(d/'spec.json');geo=read(d/'geometry.json')
V=Sdf.ValueTypeNames;mass=.305;R=plan['radius'];H=plan['height'];r=R-.00018
hz=H*.83;I=mass*(3*R*R+hz*hz)/12;inertia=(I,I,mass*R**2/2)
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
 else:
  c=G.Cylinder.Define(st,path);c.CreateRadiusAttr(dim[0]);c.CreateHeightAttr(dim[1]);c.CreateAxisAttr('Z');place(c,xyz)
 c.CreatePurposeAttr('guide');c.CreateVisibilityAttr('invisible');u=c.GetPrim()
 B.CollisionAPI.Apply(u).CreateCollisionEnabledAttr(True)
 S.MaterialBindingAPI.Apply(u).Bind(contact,materialPurpose='physics')
for state,entries in plan['poses'].items():
 path=str(d/(state+'.usdc'));st=Usd.Stage.CreateNew(path)
 G.SetStageMetersPerUnit(st,1);G.SetStageUpAxis(st,G.Tokens.z);B.SetStageKilogramsPerUnit(st,1)
 w=G.Xform.Define(st,'/World');st.SetDefaultPrim(w.GetPrim())
 sim=B.Scene.Define(st,'/World/Physics');sim.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1));sim.CreateGravityMagnitudeAttr(9.81)
 G.Scope.Define(st,'/World/Looks');mats={k:material(k,v) for k,v in geo['mats'].items()}
 contact=S.Material.Define(st,'/World/Looks/Contact');m=B.MaterialAPI.Apply(contact.GetPrim())
 m.CreateStaticFrictionAttr(.46);m.CreateDynamicFrictionAttr(.37);m.CreateRestitutionAttr(.04)
 G.Xform.Define(st,'/World/Kitchen')
 for item in plan['room']:
  if item['collide']:collision('/World/Kitchen/'+item['name']+'_collision',item['pos'],item['size'],Rotation.from_euler('xyz',item['rot']).as_matrix())
 for k,v in entries.items():
  p='/World/'+k;root=G.Xform.Define(st,p);place(root,v['xyz'],v['R'])
  B.RigidBodyAPI.Apply(root.GetPrim()).CreateRigidBodyEnabledAttr(True)
  m=B.MassAPI.Apply(root.GetPrim());m.CreateMassAttr(mass);m.CreateDiagonalInertiaAttr(Gf.Vec3f(*inertia))
  m.CreateCenterOfMassAttr(Gf.Vec3f(0,0,hz/2));m.CreatePrincipalAxesAttr(Gf.Quatf(1,0,0,0))
  for j,(z0,z1,rad) in enumerate([(0.,H*.692,r),(H*.692,H*.754,.80*r),(H*.754,H,.464*r)]):
   collision(p+'/proxy'+str(j),[0,0,(z0+z1)/2],(rad,z1-z0))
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
 assert sum(a.HasAPI(B.RigidBodyAPI) for a in check.Traverse())==11
 assert all(a.GetAttribute('inputs:file').Get().resolvedPath for a in check.Traverse() if a.HasAttribute('inputs:file'))
save(d/'physics.json',dict(mass_kg=mass,com_m=[0,0,hz/2],diagonal_kg_m2=inertia,mu_s=.46,mu_d=.37,bounce=.04,proxy_r_m=r,source='engineering assumptions, nominal filled liquid in rigid container. No identified fill, friction or slosh.',sensitivity=dict(kg=[.18,.35],mu=[.25,.6])))

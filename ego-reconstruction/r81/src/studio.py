"""Blender 5.1 scene builder. The only image inputs are registered surface atlases."""
from pathlib import Path
import bpy,json,os,sys,math,hashlib
from math import cos,sin,pi
from mathutils import Matrix,Vector
args=sys.argv[sys.argv.index('--')+1:]
version=args[0];action=args[1]
D=Path('results',version).resolve();D.mkdir(exist_ok=True,parents=True)
read=lambda p:json.loads(Path(p).read_text('utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
q=read('registration.json');world=read('world.json')
assert sha('registration.json')==world['registration']
key=q['case'];kitchen=key=='sponge'
cfg=read('recipes/'+version+'.json')
def setup(s):
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX';pref.get_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 s.render.engine='CYCLES';s.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
 s.render.resolution_x=1920;s.render.resolution_y=1456;s.render.resolution_percentage=50
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.view_settings.view_transform='Standard';s.view_settings.exposure=cfg['exposure']
 s.cycles.samples=8;s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.cycles.seed=663;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
 s.render.use_persistent_data=True
def view(i,eye='left'):
 v=q['cameras'][eye+'_'+str(i)];cam=s.camera;cam.matrix_world=Matrix(v['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
 cam.data.lens=v['K'][0][0]*36/1920
 cam.data.shift_x=(960-v['K'][0][2])/1920;cam.data.shift_y=(v['K'][1][2]-728)/1920
 bpy.context.view_layer.update()
def snap(i,eye='left',suffix=''):
 view(i,eye)
 s.render.filepath=str(D/(eye+'_'+str(i)+suffix+'.png'));bpy.ops.render.render(write_still=True)
def bind():
 return {name:sha(file)for name,file in [('world','world.json'),('registration','registration.json'),('recipe','recipes/'+version+'.json'),('mesh',D/'scene.blend'),('glb',D/'scene.glb')]}
if action!='build':
 assert read(D/'binding.json')==bind()
 bpy.ops.wm.open_mainfile(filepath=str(D/'scene.blend'))
 s=bpy.context.scene;setup(s)
 if action=='audit':
  s.render.resolution_percentage=100;s.cycles.samples=10
  for i in q['reserved'][:2]:
   for eye in ['left','right']:snap(i,eye)
 elif action=='reveal':
  for o in s.objects:
   if o.parent and o.parent.name in world['bodies']:o.hide_render=True
  snap(0,suffix='_empty')
 elif action=='play':
  record=read('state.json')
  assert record['world']==sha('world.json')
  for name,v in record['peak'].items():
   o=s.objects[name];o.location=v[:3];o.rotation_mode='QUATERNION';o.rotation_quaternion=v[3:7]
  snap(0,suffix='_lift')
 assert read(D/'binding.json')==bind();sys.exit(0)

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;setup(s);s.unit_settings.system='METRIC';s.world=bpy.data.worlds.new('World')
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(*cfg['world'],1)
bpy.ops.object.camera_add();s.camera=bpy.context.object;s.camera.data.sensor_fit='HORIZONTAL';s.camera.data.sensor_width=36;s.camera.data.clip_start=.01
def area(pos,size,power,color):
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color
 o.rotation_euler=(Vector((.86,.5,0) if kitchen else (0,.25,0))-o.location).to_track_quat('-Z','Y').to_euler()
for lamp in cfg['lamps']:area(*lamp)
palette={'black':'19191b','porcelain':'f9f6e9','ceramic':'a4acb8','cobalt':'201867','azure':'1f54aa','navy':'171755','foam':'eee15c','fiber':'06401b','lime':'319831','lemon':'eac931','jade':'075421','paper':'dfdbce','plum':'502e9c','steel':'acafb1','cabinet':'b3b4aa','socket':'d1d1c5','chalk':'bfc8cc','baseboard':'777063','limestone':'c2bfad','birch':'99827a','nickel':'888c90','card':'987b52','tape':'aa8761','cord':'999785','tile':'acacac','granite':'635851','print':'6c6387'}
def color(code):return tuple((c/255)**2.2 for c in bytes.fromhex(code))+(1.,)
mats={}
def material(name):
 if name in mats:return mats[name]
 m=mats[name]=bpy.data.materials.new(name);m.use_nodes=True
 t=m.node_tree;b=t.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=color(cfg.get('colors',{}).get(name,palette[name]))
 b.inputs['Roughness'].default_value=cfg['roughness'].get(name,.53)
 if name in ['steel','nickel']:b.inputs['Metallic'].default_value=.81
 if name in q['atlases']:
  a=q['atlases'][name];img=Path(a['file']).resolve()
  assert sha(img)==a['sha256']
  tex=t.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(img));tex.image.pack();tex.extension='EXTEND'
  t.links.new(tex.outputs[0],b.inputs['Base Color'])
  # A limited fill term compensates for light baked into sampled colours.
  t.links.new(tex.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=cfg['fill'].get(name,.0)
 if name in ('foam','fiber','paper','chalk','granite','card','print','steel'):
  n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value={'foam':87,'fiber':120,'chalk':52,'paper':145,'steel':280}.get(name,175)
  bump=t.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00075 if name in ('foam','fiber') else .0001
  bump.inputs['Strength'].default_value=.48 if name in ('foam','fiber') else .12
  t.links.new(n.outputs['Fac'],bump.inputs['Height']);t.links.new(bump.outputs[0],b.inputs['Normal'])
 return m
def mesh(tag,V,F):
 m=bpy.data.meshes.new(tag);m.from_pydata(V,[],F);m.update();o=bpy.data.objects.new(tag,m);s.collection.objects.link(o)
 for f in m.polygons:f.use_smooth=True
 return o
def rings(tag,rows,inside=False):
 n=len(rows[0]);fs=[]
 for j in range(len(rows)-1):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;fs.append([a,b,b+n,a+n])
 if inside:fs.append(list(range((len(rows)-1)*n,len(rows)*n)))
 return mesh(tag,sum(rows,[]),fs)
roots={}
for name,v in world['bodies'].items():
 o=roots[name]=bpy.data.objects.new(name,None);o.location=v['position'];o.rotation_euler.z=v['angle'];o['mass_kg_assumed']=v['mass'];s.collection.objects.link(o)
for item in world['parts']:
 n=item['id'];kind=item['kind'];m=item['material']
 if kind=='box':
  bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.dimensions=item['size'];bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  if item['bevel']>0:
   be=o.modifiers.new('Soft edge','BEVEL');be.width=item['bevel'];be.segments=4;be.harden_normals=True
 elif kind=='cylinder':
  bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=item['radius'],depth=item['height']);o=bpy.context.object
  if item['axis']=='y':o.rotation_euler.x=pi/2
  be=o.modifiers.new('Machined','BEVEL');be.width=min(.0015,item['height']/4);be.segments=3;be.harden_normals=True
 elif kind=='revolve':
  o=rings(n,[[(r*cos(i*pi/56),r*sin(i*pi/56),z) for i in range(112)] for r,z in item['profile']])
 elif kind=='basin':
  rows=[]
  for w,d,z,r in item['rings']:
   row=[]
   for j in range(4):
    for i in range(13):
     a=(j+i/12)*pi/2;row.append(((w/2-r)*(1 if j in (0,3) else -1)+r*cos(a),(d/2-r)*(1 if j<2 else -1)+r*sin(a),z))
   rows.append(row)
  o=rings(n,rows,True)
 elif kind=='cloth':
  N=54;M=28;V=[(.265*(i/N-.5),.155*(j/M-.5),.005*sin(i*.77+j*.18)+.002*cos(j*.56)+.008*sin(j*.12))for j in range(M+1)for i in range(N+1)]
  o=mesh(n,V,[[i,i+1,i+N+2,i+N+1]for i in range(M*(N+1)) if i%(N+1)<N]);o.modifiers.new('Hem','SOLIDIFY').thickness=.002
 elif kind=='tube':
  curve=bpy.data.curves.new(n,'CURVE');curve.dimensions='3D';curve.bevel_depth=item['radius'];curve.bevel_resolution=5
  points=item['points'];sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
  for bp,pt in zip(sp.bezier_points,points):
   bp.co=pt;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
  o=bpy.data.objects.new(n,curve);s.collection.objects.link(o)
 else:raise ValueError(kind)
 o.name=n;o.location=item['position'];o.rotation_euler.z=item.get('angle',0)
 if item.get('body'):o.parent=roots[item['body']]
 o.data.materials.append(material(m))
 if m in q['atlases']:
  atlas=q['atlases'][m];l,b,r,t=atlas['box'];uv=o.data.uv_layers.active or o.data.uv_layers.new()
  for loop in o.data.loops:
   v=o.data.vertices[loop.vertex_index].co+o.location
   uv.data[loop.index].uv=((v.x-l)/(r-l),((v.y if atlas['axes']=='xy' else v.z)-b)/(t-b))
view(0)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'scene.blend'))
bpy.ops.export_scene.gltf(filepath=str(D/'scene.glb'),export_format='GLB',export_apply=True,export_cameras=True,export_extras=True)
(D/'binding.json').write_text(json.dumps(bind(),indent=2))
for i in cfg['views']:assert i in q['train'];snap(i)

"""Procedural lathe mesh with independent UV regions, calibrated cameras and export."""
import bpy,os,sys,math,json
from pathlib import Path
from mathutils import Vector,Matrix
from math import pi,sin,cos
stage,mode=sys.argv[-2:]
D=Path(os.environ['A'])/'results'/stage
spec=json.loads((D/'spec.json').read_text(encoding='utf8'));fine=stage!='initial'
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
s.unit_settings.system='METRIC';s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.cycles.seed=663
s.render.resolution_x=1920;s.render.resolution_y=1456;s.render.resolution_percentage=100 if mode=='blind' else 65
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.use_persistent_data=True
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Sky');s.world.color=(.68,.71,.76)
s.view_settings.exposure=spec['edit'].get('exposure',.0)
bpy.context.preferences.filepaths.save_version=0
mats={};objects={};roots={}
def rgb(v):
 return tuple(((c+.055)/1.055)**2.4 if c>.04045 else c/12.92 for c in [int(v[i:i+2],16)/255 for i in range(0,6,2)])
def material(key,skin=''):
 k=skin or ('flat_'+key if key in ['stone','tile'] else key)
 if k in mats:return mats[k]
 m=bpy.data.materials.new(k);m.use_nodes=True;n=m.node_tree;b=n.nodes.get('Principled BSDF')
 col=rgb(spec['colors'][key]);b.inputs['Base Color'].default_value=(*col,1)
 m.diffuse_color=(*col,1)
 b.inputs['Roughness'].default_value=spec['rough'].get(key,.56)
 b.inputs['Metallic'].default_value=.36 if key=='iron' else 0.
 b.inputs['Specular IOR Level'].default_value=.19 if key!='neck' else .42
 if skin:
  tex=n.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(D/'textures'/(skin+'.png')));tex.image.pack()
  tex.image.filepath='//textures/'+skin+'.png';tex.extension='EXTEND'
  n.links.new(tex.outputs['Color'],b.inputs['Base Color'])
 if fine:
  # A low-frequency indirect lighting term compensates measured appearance under the open proxy room.
  ref=spec['edit']['emission'];L=n.nodes.new('ShaderNodeEmission');L.inputs['Strength'].default_value=ref.get(key,ref['default'])
  if skin:n.links.new(tex.outputs['Color'],L.inputs['Color'])
  else:L.inputs['Color'].default_value=(*col,1)
  if stage=='detail':
   ao=n.nodes.new('ShaderNodeAmbientOcclusion');ao.samples=12;ao.inputs['Distance'].default_value=.083
   if skin:n.links.new(tex.outputs['Color'],ao.inputs['Color'])
   else:ao.inputs['Color'].default_value=(*col,1)
   n.links.new(ao.outputs['Color'],L.inputs['Color'])
  mix=n.nodes.new('ShaderNodeAddShader')
  n.links.new(L.outputs[0],mix.inputs[0]);n.links.new(b.outputs[0],mix.inputs[1]);n.links.new(mix.outputs[0],n.nodes.get('Material Output').inputs[0])
 mats[k]=m;return m
def root(name):
 o=bpy.data.objects.new(name,None);s.collection.objects.link(o);roots[name]=o;return o
env=root('Kitchen')
for item in spec['room']:
 k=item['name'];x,y,z=item['size']
 bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name=k;o.parent=env;o.dimensions=(x,y,z)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.rotation_euler=item['rot'];o.location=item['pos']
 o.data.materials.append(material(item['color']))
 if item['skin']:
  skin=item['skin'];o.data.materials.append(material(item['color'],skin))
  axis,sign,uaxis,vaxis={'wood':(0,1,1,2),'side':(0,-1,1,2),'stone':(2,1,0,1),'return':(2,1,0,1),'tile':(1,-1,0,2)}[skin]
  for f in o.data.polygons:
   if sign*f.normal[axis]<.99:continue
   f.material_index=1
   for j in f.loop_indices:
    pt=o.data.vertices[o.data.loops[j].vertex_index].co
    o.data.uv_layers.active.data[j].uv=(pt[uaxis]/item['size'][uaxis]+.5,pt[vaxis]/item['size'][vaxis]+.5)
 if item['bevel']:
  mod=o.modifiers.new('Roundover','BEVEL');mod.width=min(item['bevel'],min(item['size'])*.28);mod.segments=4
  mod.harden_normals=True
 o['collision_proxy']=item['collide'];objects[k]=o
def make(name,points,faces,uv,labels,parent,materials):
 me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.update();o=bpy.data.objects.new(name,me)
 s.collection.objects.link(o);o.parent=parent;objects[name]=o
 for m in materials:me.materials.append(m)
 layer=me.uv_layers.new(name='UVMap')
 for i,f in enumerate(me.polygons):
  f.material_index=labels[i]
  for j,st in zip(f.loop_indices,uv[i]):layer.data[j].uv=st
  f.use_smooth=abs(f.normal.z)<.91 and not name.endswith('ribs')
 return o
def bottle(k):
 p=root(k);p['asset_id']=k;p['rigid']=True
 N=72 if fine else 32;H=spec['height'];R=spec['radius'];A=spec['profile'];V=[];faces=[];labels=[];uv=[]
 for z,r in A:
  for j in range(N):V.append((r*cos(2*pi*j/N),r*sin(2*pi*j/N),z))
 for t in range(len(A)-1):
  for j in range(N):
   l=(j+1)%N;f=[t*N+j,t*N+l,(t+1)*N+l,(t+1)*N+j]
   faces.append(f);z1=A[t][0]/H;z2=A[t+1][0]/H
   labels.append((0 if z1<.75 else 1 if z1<.823 else 2) if fine else (0 if t<2 else 2))
   uv.append([(j/N,z1),(j/N+1/N,z1),(j/N+1/N,z2),(j/N,z2)])
 for t,face in enumerate([list(reversed(range(N))),list(range(len(V)-N,len(V)))]):
  faces.append(face);labels.append((4 if t==0 else 3) if fine else (0 if t==0 else 2));uv.append([(.5+.5*V[idx][0]/A[-1][1],.5+.5*V[idx][1]/A[-1][1]) for idx in face])
 materials=[material('red',k+'_sleeve' if fine else ''),material('neck'),material('cap')]
 if fine:materials.extend([material('cap','lidprint'),material('wine')])
 make(k+'_vessel',V,faces,uv,labels,p,materials)
 if fine:
  V=[];faces=[];uv=[]
  for j in range(56):
   ang=j*pi/28
   m=len(V)
   for z in [.86*H,.977*H]:
    for rr,da in [(R*.451,-.018),(R*.476,-.013),(R*.476,.013),(R*.451,.018)]:
     V.append([rr*cos(ang+da),rr*sin(ang+da),z])
   for v in [[0,1,5,4],[1,2,6,5],[2,3,7,6],[4,5,6,7],[3,2,1,0]]:
    faces.append([m+a for a in v]);uv.append([(0,0)]*4)
  make(k+'_ribs',V,faces,uv,[0]*len(faces),p,[material('cap')])
for k in spec['poses']['start']:bottle(k)
def layout(state):
 for k,v in spec['poses'][state].items():
  o=roots[k];o.location=v['xyz'];o.rotation_mode='QUATERNION';o.rotation_quaternion=Matrix(v['R']).to_quaternion()
 bpy.context.view_layer.update()
for pos,wid,watt,col in [((1.43,-.88,1.37),1.12,12,(.91,.95,1)),((-.4,-.48,1.69),1.4,7,(.93,.96,1))]:
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=watt;o.data.size=wid;o.data.color=col
 o.rotation_euler=(Vector((.61,-.33,0))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.015
def view(name):
 rec=spec['views'][name];layout(rec['pose']);cam.matrix_world=Matrix(rec['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
 cam.data.lens=rec['K'][0][0]*36/1920
def dump():
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();geo={}
 for k,o in objects.items():
  ob=o.evaluated_get(dg);me=ob.to_mesh();me.calc_loop_triangles();tri=me.loop_triangles;layer=me.uv_layers.active
  geo[k]=dict(root=o.parent.name,points=[list(o.matrix_local@v.co) for v in me.vertices],tri=[list(t.vertices) for t in tri],slots=[t.material_index for t in tri],materials=[m.name for m in me.materials],uv=[list(layer.data[j].uv) for t in tri for j in t.loops] if len(me.materials)>1 else [])
  ob.to_mesh_clear()
 info={k:dict(rgb=list(m.diffuse_color)[:3],rough=m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value,image=(k+'.png') if (D/'textures'/(k+'.png')).exists() else '') for k,m in mats.items()}
 (D/'geometry.json').write_text(json.dumps(dict(geo=geo,mats=info),separators=(',',':')))
if mode=='dev':
 view('left_0')
 if fine:
  dump()
  for state,vid in [('start','left_0'),('end','left_1043')]:
   view(vid)
   # GLB uses the PBR branch only. Preserve the Blender calibration in the saved native scene.
   for m in mats.values():
    n=m.node_tree;n.links.new(n.nodes.get('Principled BSDF').outputs[0],n.nodes.get('Material Output').inputs[0])
   bpy.ops.export_scene.gltf(filepath=str(D/(state+'.glb')),export_format='GLB',export_apply=True,export_cameras=True)
   for m in mats.values():
    n=m.node_tree;n.links.new(next(node for node in n.nodes if node.type=='ADD_SHADER').outputs[0],n.nodes.get('Material Output').inputs[0])
  view('left_0')
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'scene.blend'))
for name in (['left_2','right_2','left_1040','right_1040'] if mode=='blind' else ['left_6','left_1036','right_6','right_1036']):
 view(name);s.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)

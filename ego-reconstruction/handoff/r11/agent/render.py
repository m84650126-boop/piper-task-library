import bpy,math,os,json,sys
from mathutils import Vector,Matrix
from math import sin,cos,pi
from pathlib import Path
k,stage,mode=sys.argv[-3:];D=Path(os.environ['A'])/'results'/k/stage
spec=json.loads((D/'spec.json').read_text());fine=True
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
s.unit_settings.system='METRIC';s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.cycles.seed=663
s.render.resolution_x=1920;s.render.resolution_y=1456;s.render.resolution_percentage=50
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.use_persistent_data=True
s.view_settings.view_transform='Standard';s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
s.world=bpy.data.worlds.new('Sky');s.world.color=spec['ambient']
bpy.context.preferences.filepaths.save_version=0
mats={};objects={};roots={};meta={}
def rgb(v):return tuple(((c+.055)/1.055)**2.4 if c>.04045 else c/12.92 for c in [int(v[i:i+2],16)/255 for i in (0,2,4)])
def material(v,use):
 skin=v['skin'] if use else '';col=rgb(v['color']);rough=v['rough'];name=skin or 'Tone_'+v['color']+'_'+str(int(rough*100))
 if name in mats:return mats[name]
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;b=n.nodes.get('Principled BSDF')
 b.inputs['Base Color'].default_value=(*col,1);m.diffuse_color=(*col,1)
 b.inputs['Roughness'].default_value=rough
 b.inputs['Metallic'].default_value=v.get('metal',0.)
 b.inputs['Specular IOR Level'].default_value=.14 if rough>.36 else .225
 if v['name']=='GlossPorcelain':b.inputs['Specular IOR Level'].default_value=.30
 if skin:
  tex=n.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(D/'textures'/(skin+'.png')));tex.image.pack()
  tex.image.filepath='//textures/'+skin+'.png';tex.extension='EXTEND';n.links.new(tex.outputs['Color'],b.inputs['Base Color'])
 if fine:
  strength=v.get('fill',spec['fill'])
  L=n.nodes.new('ShaderNodeEmission');L.inputs['Strength'].default_value=strength
  lamp=n.nodes.new('ShaderNodeLightPath');scal=n.nodes.new('ShaderNodeMath');scal.operation='MULTIPLY';scal.inputs[1].default_value=strength;n.links.new(lamp.outputs['Is Camera Ray'],scal.inputs[0]);n.links.new(scal.outputs[0],L.inputs['Strength'])
  ao=n.nodes.new('ShaderNodeAmbientOcclusion');ao.samples=6;ao.inputs['Distance'].default_value=.070
  if skin:n.links.new(tex.outputs['Color'],ao.inputs['Color'])
  else:ao.inputs['Color'].default_value=(*col,1)
  n.links.new(ao.outputs['Color'],L.inputs['Color'])
  mix=n.nodes.new('ShaderNodeAddShader');n.links.new(L.outputs[0],mix.inputs[0]);n.links.new(b.outputs[0],mix.inputs[1]);n.links.new(mix.outputs[0],n.nodes.get('Material Output').inputs[0])
 if v.get('glass'):
  output=n.nodes.get('Material Output');mix=n.nodes.new('ShaderNodeMixShader');tr=n.nodes.new('ShaderNodeBsdfTransparent')
  tr.inputs[0].default_value=(.88,.91,.96,1)
  mix.inputs[0].default_value=v['glass']
  n.links.new(output.inputs[0].links[0].from_socket,mix.inputs[1]);n.links.new(tr.outputs[0],mix.inputs[2]);n.links.new(mix.outputs[0],output.inputs[0])
  b.inputs['Alpha'].default_value=1-v['glass']*.48
  m.surface_render_method='DITHERED'
 mats[name]=m;meta[name]=dict(rgb=col,rough=rough,image=skin+'.png' if skin else '',metal=v.get('metal',0),alpha=1-v.get('glass',0))
 return m
def root(name):
 o=bpy.data.objects.new(name,None);s.collection.objects.link(o);roots[name]=o;return o
for name in ['Room',*spec['bodies']]:root(name)
def mesh(name,V,F):
 me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.update();o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o
def special(v):
 V=[];F=[];kind=v['kind'];size=v['size']
 if kind=='sheet':
  o=mesh(v['name'],v['V'],v['F'])
  if v.get('thick'):
   thick=o.modifiers.new('Thickness','SOLIDIFY');thick.thickness=v['thick'];thick.offset=0.
 else:raise ValueError(kind)
 return o
for v in spec['shapes']:
 name=v['name'];kind=v['kind'];d=v['size']
 if kind=='box':
  bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.dimensions=d
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 elif kind=='cylinder':
  bpy.ops.mesh.primitive_cylinder_add(vertices=128 if d[0]>.1 else 40,radius=d[0],depth=d[1]);o=bpy.context.object
 elif kind=='sphere':
  bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=56,radius=d[0]);o=bpy.context.object
 elif kind=='torus':
  bpy.ops.mesh.primitive_torus_add(major_segments=128,minor_segments=10,major_radius=d[0],minor_radius=d[1]);o=bpy.context.object
 else:o=special(v)
 o.name=name;o.parent=roots[v['root']];o.location=v['xyz'];o.rotation_mode='QUATERNION';o.rotation_quaternion=Matrix(v['R']).to_quaternion();objects[name]=o
 o.data.materials.append(material(v,False))
 if v['skin']:o.data.materials.append(material(v,True))
 layer=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for f in o.data.polygons:
  if kind in ['sphere','torus','sheet'] or (kind=='cylinder' and abs(f.normal.z)<.1):f.use_smooth=True
  if not v['skin']:continue
  face=v.get('face','+z')
  if kind in ['box','cylinder'] and face not in ['all','edge'] and f.normal['xyz'.index(face[1])]*(1 if face[0]=='+' else -1)<.95:continue
  f.material_index=1
  for j in f.loop_indices:
   pt=o.data.vertices[o.data.loops[j].vertex_index].co
   if kind=='box':
    orient=max(range(3),key=lambda i:abs(f.normal[i]));ia,ib=[(1,2),(0,2),(0,1)][orient];u=pt[ia]/d[ia]+.5;w=pt[ib]/d[ib]+.5
   elif kind=='cylinder':u=pt[0]/(2*d[0])+.5;w=pt[1]/(2*d[0])+.5
   elif kind=='sheet':u,w=v['UV'][o.data.loops[j].vertex_index]
   elif kind=='sphere':
    u=(math.atan2(pt[1],pt[0])+pi)/(2*pi);w=.5+math.asin(max(-1,min(1,pt[2]/d[0])))/pi
    if u<.001 and f.center.y>0:u=1.
    if u>.999 and f.center.y<0:u=0.
   layer.data[j].uv=(u,w)
 if v['bevel']:
  mod=o.modifiers.new('Roundover','BEVEL');mod.width=v['bevel'];mod.segments=3;mod.harden_normals=True
def view(key):
 a=spec['views'][key]
 for v in spec['shapes']:
  if 'V2' in v:
   o=objects[v['name']];o.data.vertices.foreach_set('co',[c for p in v['V' if a['pose']=='start' else 'V2'] for c in p]);o.data.update()
 for n,t in spec['poses'][a['pose']].items():
  o=roots[n];o.location=t['xyz'];o.rotation_mode='QUATERNION';o.rotation_quaternion=Matrix(t['R']).to_quaternion()
 cam.matrix_world=Matrix(a['T'])@Matrix.Diagonal((1.,-1.,-1.,1.));cam.data.lens=a['K'][0][0]*36/1920;bpy.context.view_layer.update()
for pos,wid,watt,col,target in spec['lights']:
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=watt;o.data.size=wid;o.data.color=col
 o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.012
def dump(state):
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();geo={}
 for key,o in objects.items():
  ob=o.evaluated_get(dg);me=ob.to_mesh();me.calc_loop_triangles();tri=me.loop_triangles;layer=me.uv_layers.active
  geo[key]=dict(root=o.parent.name,points=[list(o.matrix_local@v.co) for v in me.vertices],tri=[list(t.vertices) for t in tri],slots=[t.material_index for t in tri],materials=[m.name for m in me.materials],uv=[list(layer.data[j].uv) for t in tri for j in t.loops] if len(me.materials)>1 else [])
  ob.to_mesh_clear()
 (D/('geometry_'+state+'.json')).write_text(json.dumps(dict(geo=geo,mats=meta),separators=(',',':')))
view('start_0_left')
if fine and mode!='quick':

 for state in ['start','end']:
  view(state+'_0_left');dump(state)
  for m in mats.values():
   n=m.node_tree;n.links.new(n.nodes.get('Principled BSDF').outputs[0],n.nodes.get('Material Output').inputs[0])
  bpy.ops.export_scene.gltf(filepath=str(D/(state+'.glb')),export_format='GLB',export_apply=True,export_cameras=True)
  for m in mats.values():
   n=m.node_tree;n.links.new(next(node for node in n.nodes if node.type==('MIX_SHADER' if any(t.type=='MIX_SHADER' for t in n.nodes) else 'ADD_SHADER')).outputs[0],n.nodes.get('Material Output').inputs[0])
  bpy.ops.wm.save_as_mainfile(filepath=str(D/(state+'.blend')))
for key in ['start_0_left','end_0_left']:
 view(key);s.render.filepath=str(D/(key+'.png'));bpy.ops.render.render(write_still=True)

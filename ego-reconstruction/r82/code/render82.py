"""Load an immutable Blender seed. Apply only shared, bounded operators and render the final file."""
import bpy,sys,os,json,math
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from common82 import *
from mathutils import Matrix,Vector
root,tag,action=sys.argv[sys.argv.index('--')+1:];root=P(root).resolve()
seed=root/'seed';out=root/tag;out.mkdir(exist_ok=True)
q=read(root/'split.json')
need(sha(seed/'scene.blend')==q['seed']['mesh'],'seed drift')
def load(p):
 global s
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX';pref.get_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 s.render.engine='CYCLES';s.cycles.device='GPU' if any(d.use for d in pref.devices)else 'CPU'
 s.render.use_persistent_data=True;s.cycles.seed=663;s.render.use_stamp=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
 s.render.resolution_x,s.render.resolution_y=q['wh'];s.render.resolution_percentage=50
 s.cycles.samples=6;s.cycles.use_denoising=True
def snap(i,eye='left',suffix=''):
 v=q['cameras'][eye+'_'+str(i)];c=s.camera;w,h=q['wh'];K=v['K']
 c.matrix_world=Matrix(v['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
 c.data.lens=K[0][0]*36/w;c.data.sensor_width=36;c.data.shift_x=(w/2-K[0][2])/w;c.data.shift_y=(K[1][2]-h/2)/w
 bpy.context.view_layer.update();s.render.filepath=str(out/(eye+'_'+str(i)+suffix+'.png'));bpy.ops.render.render(write_still=True)
def label():
 s.cycles.samples=1;s.cycles.use_denoising=False;s.cycles.filter_width=.02
 s.view_settings.view_transform='Raw';s.view_settings.exposure=0
 s.render.image_settings.color_depth='16';s.world.use_nodes=False;s.world.color=(0,0,0)
 catalog={}
 for o in s.objects:
  if o.type not in ['MESH','CURVE']or not len(o.data.materials):continue
  mat=o.data.materials[0];b=mat.node_tree.nodes.get('Principled BSDF')
  if b is None:continue
  idx=len(catalog)+1
  catalog[idx]=dict(name=o.name,material=mat.name,body=o.parent.name if o.parent else None,base=list(b.inputs['Base Color'].default_value)[:3],metallic=b.inputs['Metallic'].default_value,rough=b.inputs['Roughness'].default_value,origin=list(o.matrix_world.translation),size=list(o.dimensions))
  m=bpy.data.materials.new('id');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
  e=t.nodes.new('ShaderNodeEmission');t.links.new(e.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
  x=t.nodes.new('ShaderNodeCombineXYZ');t.links.new(x.outputs[0],e.inputs[0]);x.inputs[0].default_value=idx/256
  z=t.nodes.new('ShaderNodeMath');z.operation='MULTIPLY';z.inputs[1].default_value=.2
  t.links.new(t.nodes.new('ShaderNodeCameraData').outputs['View Z Depth'],z.inputs[0]);t.links.new(z.outputs[0],x.inputs[1])
  t.links.new(t.nodes.new('ShaderNodeLayerWeight').outputs['Facing'],x.inputs[2])
  o.data.materials.clear();o.data.materials.append(m)
 save(out/'catalog.json',catalog)
 for i in q['dev']:snap(i,suffix='_id')
def image_node(t,file,non=False):
 a=t.nodes.new('ShaderNodeTexImage');a.image=bpy.data.images.load(str(out/file))
 if non:a.image.colorspace_settings.name='Non-Color'
 a.image.pack();a.extension='EXTEND';return a
def texture(mat,v):
 t=mat.node_tree;b=t.nodes.get('Principled BSDF')
 im=image_node(t,v['rgb']);t.links.new(im.outputs[0],b.inputs['Base Color']);t.links.new(im.outputs[0],b.inputs['Emission Color'])
 b.inputs['Emission Strength'].default_value=v['fill']
 r=image_node(t,v['rough'],True);t.links.new(r.outputs[0],b.inputs['Roughness'])
 h=image_node(t,v['height'],True);bump=t.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0003;bump.inputs['Strength'].default_value=v['strength']
 t.links.new(h.outputs[0],bump.inputs['Height']);t.links.new(bump.outputs[0],b.inputs['Normal'])
def build():
 plan=read(out/'edits.json')
 for name,data in plan['textures'].items():texture(bpy.data.materials[name],data)
 for n,f in plan['materials'].items():
  b=bpy.data.materials[n].node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value=tuple(f['base'])+(1.,)
  b.inputs['Roughness'].default_value=f['rough']
  if f.get('detail',0)>.015:
   t=bpy.data.materials[n].node_tree
   tex=t.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=185;tex.inputs['Detail'].default_value=3
   t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['Object'],tex.inputs[0])
   signal=t.nodes.new('ShaderNodeMath');signal.operation='MULTIPLY_ADD'
   signal.inputs[1].default_value=f['detail'];signal.inputs[2].default_value=f['rough']-.5*f['detail']
   signal.use_clamp=True;t.links.new(tex.outputs[0],signal.inputs[0]);t.links.new(signal.outputs[0],b.inputs['Roughness'])
   bump=t.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=f['detail'];bump.inputs['Distance'].default_value=.00032
   if b.inputs['Normal'].is_linked:t.links.new(b.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
   t.links.new(tex.outputs[0],bump.inputs['Height']);t.links.new(bump.outputs[0],b.inputs['Normal'])
 for o in plan['boxes']:
  bpy.ops.mesh.primitive_cube_add(size=1,location=o['position']);b=bpy.context.object;b.name=o['id'];b.dimensions=o['size']
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  m=bpy.data.materials.new(o['id']);m.use_nodes=True;b.data.materials.append(m)
  mat=m.node_tree.nodes['Principled BSDF'];mat.inputs['Base Color'].default_value=tuple(o['base'])+(1.,);mat.inputs['Roughness'].default_value=.52
  mod=b.modifiers.new('joinery','BEVEL');mod.width=min(.002,min(o['size'])/5);mod.segments=3
 for op in plan.get('faces',[]):
  obj=bpy.data.objects[op['name']];m=obj.data.materials[0].copy();obj.data.materials.append(m);texture(m,op)
  uv=obj.data.uv_layers.active or obj.data.uv_layers.new();a,b=op['axes']
  for face in obj.data.polygons:
   if face.normal[op['axis']]*op['sign']<.98:continue
   face.material_index=len(obj.data.materials)-1
   for loop_index in face.loop_indices:
    u=obj.data.vertices[obj.data.loops[loop_index].vertex_index].co
    uv.data[loop_index].uv=(u[a]/obj.dimensions[a]+.5,u[b]/obj.dimensions[b]+.5)
 for op in plan.get('adjust',[]):
  o=bpy.data.objects[op['name']];o.location=op['position'];o.dimensions=op['size']
 for n,v in read(out/'world.json')['bodies'].items():
  o=bpy.data.objects[n];need((o.matrix_world.translation-Vector(v['position'])).length<1e-5,'body drift')
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True)
 bpy.ops.export_scene.gltf(filepath=str(out/'scene.glb'),export_format='GLB',export_apply=True,export_cameras=True,export_extras=True)
if action=='baseline':
 load(seed/'scene.blend')
 for i in q['dev']:snap(i)
 label()
elif action=='build':
 load(seed/'scene.blend');build();load(out/'scene.blend')
 for i in q['dev']:snap(i)
elif action=='review':
 seal=read(out/'seal.json')
 for n,h in seal['files'].items():need(sha(out/n)==h,'stale seal')
 load(out/'scene.blend');s.render.resolution_percentage=100;s.cycles.samples=10
 for i,e in views(q['groups'][seal['round']-1]):snap(i,e)
 for o in s.objects:
  if o.parent and o.parent.name in read(out/'world.json')['bodies']:o.hide_render=True
 s.render.resolution_percentage=50
 snap(q['dev'][0],suffix='_empty')
 need(sha(out/'scene.blend')==seal['files']['scene.blend'],'mesh changed')
else:raise ValueError(action)

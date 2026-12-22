"""Load an immutable Blender seed. Apply only shared, bounded operators and render the final file."""
import bpy,sys,os,json,math
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from common import *
from mathutils import Matrix,Vector
root,tag,action=sys.argv[sys.argv.index('--')+1:];root=P(root).resolve()
seed=root/'anchor';out=root/tag;out.mkdir(exist_ok=True)
q=read(root/'split.json')
need(sha(seed/'scene.blend')==read(seed/'seal.json')['files']['scene.blend'],'seed drift')
def load(p):
 global s
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX';pref.get_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 s.render.engine='CYCLES';s.cycles.device='GPU' if any(d.use for d in pref.devices)else 'CPU'
 s.render.use_persistent_data=True;s.cycles.seed=663;s.render.use_stamp=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
 s.render.resolution_x,s.render.resolution_y=q['wh'];s.render.resolution_percentage=100
 s.cycles.samples=10;s.cycles.use_denoising=True
def snap(i,eye='left',suffix=''):
 v=q['cameras'][eye+'_'+str(i)];c=s.camera;w,h=q['wh'];K=v['K']
 c.matrix_world=Matrix(v['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
 c.data.lens=K[0][0]*36/w;c.data.sensor_width=36;c.data.shift_x=(w/2-K[0][2])/w;c.data.shift_y=(K[1][2]-h/2)/w
 bpy.context.view_layer.update();s.render.filepath=str(out/(eye+'_'+str(i)+suffix+'.png'));bpy.ops.render.render(write_still=True)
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
def mask():
 s.cycles.samples=1;s.cycles.use_denoising=False;s.cycles.filter_width=.02
 s.view_settings.view_transform='Raw';s.view_settings.exposure=0
 s.render.image_settings.color_depth='16';s.world.use_nodes=False;s.world.color=(0,0,0)
 mats=list(read(root/'surfaces.json'))
 for o in s.objects:
  if o.type not in ['MESH','CURVE'] or not len(o.data.materials):continue
  name=o.data.materials[0].name;index=mats.index(name)+1 if name in mats else 0
  m=bpy.data.materials.new('Visibility');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
  e=t.nodes.new('ShaderNodeEmission');t.links.new(e.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
  x=t.nodes.new('ShaderNodeCombineXYZ');t.links.new(x.outputs[0],e.inputs[0]);x.inputs[0].default_value=index/32
  z=t.nodes.new('ShaderNodeMath');z.operation='MULTIPLY';z.inputs[1].default_value=.2
  t.links.new(t.nodes.new('ShaderNodeCameraData').outputs['View Z Depth'],z.inputs[0]);t.links.new(z.outputs[0],x.inputs[1])
  x.inputs[2].default_value=1. if o.parent else 0.
  o.data.materials.clear();o.data.materials.append(m)
def apply():
 for key,v in read(out/'material.json').items():
  texture(bpy.data.materials[key],v)
 # Replace extraneous view-baked patches on unsupported static faces with the source PBR material.
 for item in read(seed/'edits.json').get('faces',[]):
  ob=bpy.data.objects[item['name']]
  if len(ob.data.materials)>1:
   ob.data.materials[-1]=ob.data.materials[0]
 for n,v in read(out/'world.json')['bodies'].items():
  need((bpy.data.objects[n].matrix_world.translation-Vector(v['position'])).length<1.e-5,'motion changed')
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True)
 bpy.ops.export_scene.gltf(filepath=str(out/'scene.glb'),export_format='GLB',export_apply=True,export_cameras=True,export_extras=True)
dviews=[(i,'left')for i in q['dev']]
if action=='anchor':
 load(seed/'scene.blend')
 allv=dviews+sum([views(g)for g in q['groups']],[])
 for i,e in allv:snap(i,e)
 mask()
 for i,e in allv:snap(i,e,'_mask')
elif action=='build':
 load(seed/'scene.blend');apply();load(out/'scene.blend')
 for i,e in dviews:snap(i,e,'_mesh')
elif action=='test':
 load(out/'scene.blend')
 for i,e in views(q['groups'][int(tag[1:])-1]):snap(i,e,'_mesh')
else:raise ValueError(action)

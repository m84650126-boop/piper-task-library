"""Render a new calibrated view from the deliverable alone, without video, references or old R8.2."""
import sys,os,subprocess,argparse,tempfile,json
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent/'code'))
from common import *
def blender_view(args):
 import bpy
 from mathutils import Matrix
 cfg=read(args[0]);d=P(cfg['asset']);dest=P(cfg['output'])
 bpy.ops.wm.open_mainfile(filepath=str(d/'scene.blend'));s=bpy.context.scene
 prefs=bpy.context.preferences.addons['cycles'].preferences
 if not cfg['cpu']:
  prefs.compute_device_type='OPTIX';prefs.get_devices()
  for dev in prefs.devices:dev.use=dev.type=='OPTIX'
 s.render.engine='CYCLES';s.cycles.device='CPU'if cfg['cpu']else 'GPU';s.cycles.samples=10;s.cycles.seed=663
 s.cycles.use_denoising=True;s.render.resolution_percentage=100
 s.render.resolution_x,s.render.resolution_y=cfg['wh'];w,h=cfg['wh']
 v=cfg['view'];c=s.camera;K=v['K'];c.matrix_world=Matrix(v['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
 c.data.lens=K[0][0]*36/w;c.data.sensor_width=36;c.data.shift_x=(w/2-K[0][2])/w;c.data.shift_y=(K[1][2]-h/2)/w
 if cfg['hide']:
  for obj in s.objects:
   if obj.parent and obj.parent.name in read(d/'world.json')['bodies']:obj.hide_render=True
 def snap(n):
  bpy.context.view_layer.update();s.render.filepath=str(dest/n);bpy.ops.render.render(write_still=True)
 snap('view_mesh.png')
 s.cycles.samples=1;s.cycles.use_denoising=False;s.cycles.filter_width=.02
 s.view_settings.view_transform='Raw';s.view_settings.exposure=0
 s.render.image_settings.color_depth='16';s.world.use_nodes=False;s.world.color=(0,0,0)
 names=list(read(d/'material.json'))
 for o in s.objects:
  if o.type not in ['MESH','CURVE'] or not len(o.data.materials):continue
  name=o.data.materials[0].name;idx=names.index(name)+1 if name in names else 0
  m=bpy.data.materials.new('Visibility');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
  e=t.nodes.new('ShaderNodeEmission');t.links.new(e.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
  x=t.nodes.new('ShaderNodeCombineXYZ');t.links.new(x.outputs[0],e.inputs[0]);x.inputs[0].default_value=idx/32
  z=t.nodes.new('ShaderNodeMath');z.operation='MULTIPLY';z.inputs[1].default_value=.2
  t.links.new(t.nodes.new('ShaderNodeCameraData').outputs['View Z Depth'],z.inputs[0]);t.links.new(z.outputs[0],x.inputs[1])
  x.inputs[2].default_value=1. if o.parent else 0.
  o.data.materials.clear();o.data.materials.append(m)
 snap('comparison/view_mask.png')
def main():
 from hybrid import compose
 from gaussian import load
 import numpy as np
 a=argparse.ArgumentParser();a.add_argument('bundle',type=P);a.add_argument('case');a.add_argument('tag');a.add_argument('camera');a.add_argument('output',type=P)
 a.add_argument('--offset-m',nargs=3,type=float,default=[0,0,0]);a.add_argument('--hide',action='store_true');a.add_argument('--cpu-mesh',action='store_true')
 opt=a.parse_args();folder=opt.bundle.resolve();d=folder/'runs'/opt.case/opt.tag;q=read(d.parent/'split.json')
 seal=read(d/'seal.json');policy=folder/'rounds'/(opt.tag+'.json')
 need(sha(policy)==seal['policy']and sha(d.parent/'split.json')==seal['split'],'unsealed camera/recipe')
 for f in ['scene.blend','gaussians.npz','world.json','material.json']:need(sha(d/f)==seal['files'][f],'asset drift')
 v=q['cameras'].get(opt.camera)or read(opt.camera);T=np.asarray(v['T'],float);K=np.asarray(v['K'],float)
 need(T.shape==(4,4)and np.isfinite(T).all()and np.allclose(T[3],[0,0,0,1])and np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3),atol=1e-5)and np.linalg.det(T[:3,:3])>0,'rigid camera')
 need(K.shape==(3,3)and K[0,0]>0 and np.isclose(K[0,0],K[1,1],rtol=.002)and abs(K[0,1])<1.e-6,'pinhole square pixels required')
 T[:3,3]+=opt.offset_m;v['T']=T.tolist();v.setdefault('frame',-1)
 out=opt.output.resolve();out.mkdir(parents=True,exist_ok=False)
 (out/'comparison').mkdir();save(out/'surfaces.json',read(d/'material.json'))
 cfg=dict(asset=str(d),output=str(out),wh=q['wh'],view=v,cpu=opt.cpu_mesh,hide=opt.hide);save(out/'job.json',cfg)
 subprocess.run([os.getenv('BLENDER','/opt/blender/blender'),'-b','--factory-startup','--python-exit-code','11','-P',str(P(__file__).resolve()),'--',str(out/'job.json')],check=True)
 m=compose(out,out,v,'view',load(d/'gaussians.npz'),read(policy));save(out/'result.json',m);print(m)
if __name__=='__main__':
 if '--' in sys.argv:blender_view(sys.argv[sys.argv.index('--')+1:])
 else:main()

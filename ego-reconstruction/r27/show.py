"""Cycles render. No reference or video data is read here."""
from pathlib import Path
import sys,os,hashlib,json,math
import bpy,numpy as np
from mathutils import Matrix,Vector
out=Path(sys.argv[-1]).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
job=read(out/'job.json')
s=read(out/'states.json')
base=out.parent/'render/final.blend'
if sha(out/'states.json')!=job['state_hash'] or sha(out/'robot.npz')!=s['buffers'] or sha(base)!=s['visual']:raise ValueError("asset drift")
bpy.ops.wm.open_mainfile(filepath=str(base),use_scripts=False)
sc=bpy.context.scene
# Physics FK owns these transforms, including the compliant solver stop.
for key in ('Free chassis','Hinge axis'):
    o=sc.objects[key];o.rotation_mode='QUATERNION'
    for constraint in list(o.constraints):
        print(key,'replacing authored constraint with exact solver state',constraint.name)
        o.constraints.remove(constraint)
sc.render.use_compositing=False;sc.render.use_sequencer=False
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.seed=2601
sc.cycles.max_bounces=2;sc.cycles.use_denoising=True
sc.render.threads_mode='FIXED';sc.render.threads=int(os.getenv('EGO_THREADS','6'))
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.resolution_percentage=100
sc.render.use_persistent_data=True
data=bpy.data.cameras.new('optics');cam=bpy.data.objects.new('sensor',data);sc.collection.objects.link(cam);sc.camera=cam
data.sensor_fit='HORIZONTAL';data.sensor_width=36.;data.clip_start=.005
rig=[];meshes={};buf=np.load(out/'robot.npz')
for g in s['robot']:
    k=g['mesh']
    if k not in meshes:
        me=bpy.data.meshes.new('Piper '+k)
        me.from_pydata(buf['v'+k].tolist(),[],buf['f'+k].tolist())
        me.update();meshes[k]=me
        mat=bpy.data.materials.new('coating '+k);mat.use_nodes=True
        bs=next(x for x in mat.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=[max(.035,v**1.6)for v in g['color'][:3]]+[1.]
        bs.inputs['Metallic'].default_value=.25
        bs.inputs['Roughness'].default_value=.36
        me.materials.append(mat)
    obj=bpy.data.objects.new(g['body'],meshes[k]);sc.collection.objects.link(obj);rig.append(obj)
sc['r26_scene']=s['scene'];sc['r26_solver_trace']=s['trace']
def apply(p):
    ch=sc.objects['Free chassis'];lid=sc.objects['Hinge axis']
    ch.matrix_world=Matrix(p['base'])
    lid.matrix_basis=Matrix(p['base']).inverted()@Matrix(p['lid'])
    for o,T in zip(rig,p['robot'],strict=True):
        o.rotation_mode='QUATERNION'
        o.matrix_world=Matrix(T)
    bpy.context.view_layer.update()
    err=max(float(abs(np.array(o.matrix_world)-T).max()) for o,T in [(ch,p['base']),(lid,p['lid'])]+list(zip(rig,p['robot'])))
    if err>2e-6:raise ValueError(('transform',err))
    return err
def optics(v):
    w,h=v['size'];fx,fy,cx,cy=v['K']
    sc.render.resolution_x=w;sc.render.resolution_y=h
    data.lens=36*fx/w;data.shift_x=(w*.5-cx)/w;data.shift_y=(cy-h*.5)*fx/fy/w
    cam.matrix_world=Matrix(v['c2w'])@Matrix.Diagonal((1.,-1.,-1.,1.))
def overview():
    sc.render.resolution_x=540;sc.render.resolution_y=384
    data.lens=39;data.shift_x=0;data.shift_y=0
    cam.location=(-.88,-.64,.64)
    cam.rotation_euler=(Vector((0,.01,.195))-cam.location).to_track_quat('-Z','Y').to_euler()
audit=[]
def render(name,p,n):
    err=apply(p)
    sc.cycles.samples=n
    path=out/(name+'.png')
    bpy.ops.render.render(write_still=False)
    bpy.data.images['Render Result'].save_render(str(path),scene=sc)
    audit.append(dict(file=path.name,sha=sha(path),index=p['index'],pose_error=err,angle=p['angle'],rig_visible=not rig[0].hide_render,camera=[list(a)for a in cam.matrix_world]))
    (out/'receipt.json').write_text(json.dumps(audit,indent=1),'utf8')
    print(name,flush=True)
poses=s['poses']
overview();apply(poses[0])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'unified.blend'),compress=True)
a=np.array([p['angle'] for p in poses])
i=int(np.argmax(a))
for n,j in enumerate([0,int(np.searchsorted(np.maximum.accumulate(a),.15)),int(np.searchsorted(np.maximum.accumulate(a),.65)),i,(i+len(a))//2,len(a)-1]):
    render('motion'+str(n),poses[min(j,len(a)-1)],3)

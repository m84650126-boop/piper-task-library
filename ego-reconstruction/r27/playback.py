"""Bake the physical trajectory onto the unified Blender scene. Each displayed frame is one exact solver sample."""
import bpy,sys,json,hashlib,os
from pathlib import Path
from mathutils import Matrix
p=Path(sys.argv[-1]).resolve()
out=p.parent
def read(n):return json.loads((out/n).read_text('utf8'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
s=read('states.json')
if sha(out/'states.json')!=read('job.json')['state_hash']:raise ValueError('state drift')
bpy.ops.wm.open_mainfile(filepath=str(out/'unified.blend'),use_scripts=False)
sc=bpy.context.scene
if sc['r26_solver_trace']!=s['trace']:raise ValueError('trace drift')
rig=[]
for g in s['robot']:
    found=[o for o in sc.objects if o.type=='MESH' and o.data.name=='Piper '+g['mesh'] and o.name.split('.')[0]==g['body']]
    if len(found)!=1:raise ValueError(('robot binding',g,len(found)))
    rig.extend(found)
sc.frame_start=1;sc.frame_end=len(s['poses']);sc.render.fps=10
from mathutils import Vector
sc.camera.location=(-.96,-.53,.56)
sc.camera.rotation_euler=(Vector((0,0,.195))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.camera.data.lens=40.
sc.render.resolution_percentage=94
sc.cycles.samples=2;sc.cycles.max_bounces=2
sc.render.threads=int(os.getenv('EGO_THREADS','5'))
sc.render.use_persistent_data=True
from mathutils import Quaternion
import numpy as np
ch=sc.objects['Free chassis'];lid=sc.objects['Hinge axis']
for k,f in enumerate(s['poses'],1):
    for o,T in [(ch,f['base']),(lid,Matrix(f['base']).inverted()@Matrix(f['lid']))]+list(zip(rig,f['robot'],strict=True)):
        o.rotation_mode='QUATERNION';prev=o.rotation_quaternion.copy()
        o.matrix_basis=Matrix(T)
        if o.rotation_quaternion.dot(prev)<0:o.rotation_quaternion.negate()
        for a in ['location','rotation_quaternion']:o.keyframe_insert(data_path=a,frame=k)
sc.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'solver_playback.blend'),compress=True)
folder=out/'motion';folder.mkdir(exist_ok=True)
log=[];checked=[]
for k,f in enumerate(s['poses'],1):
    sc.frame_set(k)
    err=max(abs(np.asarray(o.matrix_world)-T).max() for o,T in [(ch,f['base']),(lid,f['lid'])]+list(zip(rig,f['robot'],strict=True)))
    if err>3e-6:raise ValueError(('pose mismatch',k,err))
    checked.append(float(err))
    if k not in (1,len(s['poses'])) and (k-1)%int(os.getenv('EGO_STRIDE','6')):continue
    file=folder/f'{k:03d}.png'
    bpy.ops.render.render(write_still=False)
    bpy.data.images['Render Result'].save_render(str(file),scene=sc)
    log.append(dict(index=f['index'],time=f['index']*.02,frame=k,sha=sha(file),max_error=float(err)))
    (folder/'log.json').write_text(json.dumps(log,indent=1),'utf8')
    print(k,flush=True)

(out/'playback_check.json').write_text(json.dumps(dict(count=len(checked),max_abs_error=max(checked),trace=s['trace'],file=sha(out/'solver_playback.blend'))),'utf8')

"""Inspection view using the open state on the solver timeline. No image alignment."""
import bpy,json,sys,os,numpy as np,hashlib
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[-1]).resolve().parent
state=json.loads((out/'states.json').read_text('utf8'))
job=json.loads((out/'playback_check.json').read_text('utf8')) if (out/'playback_check.json').exists() else {}
asset=out/'solver_playback.blend'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
if job and sha(asset)!=job['file']:raise ValueError('playback drift')
bpy.ops.wm.open_mainfile(filepath=str(asset),use_scripts=False)
sc=bpy.context.scene
if sc['r26_solver_trace']!=state['trace']:raise ValueError('solver mismatch')
i=int(np.argmax([p['angle'] for p in state['poses']]))
sc.frame_set(i+1);f=state['poses'][i]
if np.max(abs(np.asarray(sc.objects['Hinge axis'].matrix_world)-f['lid']))>3e-6:raise ValueError('matrix mismatch')
sc.camera.location=(-.035,-.43,.47)
sc.camera.rotation_euler=(Vector((0,0,.094))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.camera.data.lens=46
sc.render.resolution_x=960;sc.render.resolution_y=760;sc.render.resolution_percentage=100
sc.cycles.samples=12;sc.render.threads=4
bpy.ops.render.render(write_still=False)
file=out/'detail.png'
bpy.data.images['Render Result'].save_render(str(file),scene=sc)
(out/'detail.json').write_text(json.dumps(dict(trace=state['trace'],index=f['index'],angle=f['angle'],image=sha(file))),'utf8')

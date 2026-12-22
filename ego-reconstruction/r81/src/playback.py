"""Create a separate, scrubbable inspection copy of the frozen .blend from the Newton trajectories."""
import bpy, numpy as np, json,sys,hashlib
from pathlib import Path as P
read=lambda p:json.loads(P(p).read_text())
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
s=read('selection.json');q=read('state.json')
src=P('results',s['active'],'scene.blend').resolve()
assert s['state']==sha('state.json')and sha(src)==s['binding']['mesh']
assert q['world']==s['binding']['world']==sha('world.json') and sha('traces.npz')==q['trace']
assert q['all_pass']
a=np.load('traces.npz');labels=q['labels'];test,idx=q['peak_source']
bpy.ops.wm.open_mainfile(filepath=str(src))
sc=bpy.context.scene;sc.render.fps=60;sc.frame_start=1
markers=[]
for j,t in enumerate(labels):
 tr=a[t]
 assert tr.shape==(481,len(labels),7)
 offset=1+j*75
 sc.timeline_markers.new('Force | '+t,frame=offset)
 sc.timeline_markers.new('Release | '+t,frame=offset+48)
 markers.append(dict(episode=t,start=offset,end=offset+60))
 for k,key in enumerate(labels):
  o=bpy.data.objects[key];o.rotation_mode='QUATERNION'
  for it in range(0,len(tr),8):
   pose=tr[it,k];frame=offset+it//8
   o.location=pose[:3];o.rotation_quaternion=pose[[6,3,4,5]]
   for prop in ['location','rotation_quaternion']:o.keyframe_insert(data_path=prop,frame=frame)
  # Hold the terminal state, then reset an independent experiment.
  if j!=len(labels)-1:
   for prop in ['location','rotation_quaternion']:o.keyframe_insert(data_path=prop,frame=offset+74)
sc.frame_end=markers[-1]['end']
for shot in markers:
 track=a[shot['episode']]
 for it in range(0,481,8):
  sc.frame_set(shot['start']+it//8)
  for k,key in enumerate(labels):
   mat=bpy.data.objects[key].matrix_world
   assert np.linalg.norm(np.array(mat.translation)-track[it,k,:3])<1e-5
   assert abs(np.dot(mat.to_quaternion(),track[it,k,[6,3,4,5]]))>.99995
sc.frame_set(1);sc['note']='Independent 480 Hz Newton force episodes sampled every eighth step. No human interaction replay.'
dst=P('inspect.blend').resolve();bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
assert sha(src)==s['binding']['mesh']
P('playback.json').write_text(json.dumps(dict(source=sha(src),traces=q['trace'],file=sha(dst),episodes=markers,fps=60,samples_checked=len(labels)**2*61),indent=2))

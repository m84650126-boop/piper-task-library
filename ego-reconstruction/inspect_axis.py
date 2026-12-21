"""Blender axial constraint check across joint angles. Does not simulate contact."""
from pathlib import Path
import bpy,sys,json,hashlib,math
source=Path(sys.argv[-2]).resolve()
dest=Path(sys.argv[-1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
o=bpy.context.scene.objects
axis=o['Hinge axis']
members=[x for x in o if x.parent==axis and x.name.split('.')[0] in ('Knuckle','hinge')]
if not members:raise RuntimeError('no hinge centres')
rows=[]
for angle in [0,30,60,90,120]:
    axis.rotation_mode='XYZ';axis.rotation_euler=(-math.radians(angle),0,0)
    bpy.context.view_layer.update()
    for x in members:
        local=axis.matrix_world.inverted()@x.matrix_world.translation
        rows.append(dict(angle=angle,object=x.name,radial_mm=1000*math.hypot(local.y,local.z)))
dest.write_text(json.dumps(dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),rows=rows,
    max_radial_mm=max(v['radial_mm'] for v in rows),contact_validated=False),indent=2),'utf8')

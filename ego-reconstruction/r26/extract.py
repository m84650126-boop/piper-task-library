"""Read-only export in the local chassis, hinge and table frames."""
import sys,json,bpy
from pathlib import Path
from mathutils import Matrix
root=Path(sys.argv[-1]).parent
bpy.ops.wm.open_mainfile(filepath=str(root/'render/final.blend'),use_scripts=False)
s=bpy.context.scene
records=[]
for ob in s.objects:
    if ob.type not in ('MESH','CURVE'):continue
    parent=ob.parent
    node='display' if parent and parent.name=='Hinge axis' else 'chassis' if parent and parent.name=='Free chassis' else 'room'
    X=ob.matrix_world if node=='room' else parent.matrix_world.inverted()@ob.matrix_world
    lo,hi=[list(map(f,zip(*ob.bound_box))) for f in (min,max)]
    from mathutils import Vector
    bias=X@Vector([(x+y)/2 for x,y in zip(lo,hi)])
    records.append(dict(id=ob.name,node=node,center=list(bias),rotation=[list(v)for v in X.to_3x3().normalized()],size=[(y-x)*t for x,y,t in zip(lo,hi,X.to_scale())],material=[m.name for m in ob.data.materials]))
(root/'bounds.json').write_text(json.dumps(dict(parts=records,pivot=list(s.objects['Hinge axis'].location)),indent=1),'utf8')

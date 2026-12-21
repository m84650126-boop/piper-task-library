"""Extract the rest mid-surface of the generated upper towel before render-only solidification."""
import sys,hashlib,bpy,numpy as np
from pathlib import Path
asset=Path(sys.argv[-2]).resolve()
out=Path(sys.argv[-1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(asset),use_scripts=False)
layer=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.get('simulation') and
    o.parent.parent.name=='Top towel / XPBD')
layer.data.calc_loop_triangles()
points=np.array([layer.matrix_world@v.co for v in layer.data.vertices],'f')
faces=np.array([tuple(tri.vertices) for tri in layer.data.loop_triangles],np.int32)
np.savez(out,xyz=points,faces=faces,source=hashlib.sha256(asset.read_bytes()).hexdigest(),layer=layer.name)

import bpy,sys,json,os,hashlib
from pathlib import Path
from mathutils import Matrix
A=Path(os.environ['A']);stage=sys.argv[-1];D=A/'results'/stage
lock=json.loads((A/'evaluation/freeze.json').read_text())
for name,h in lock['files'].items():
 assert hashlib.sha256((A/name).read_bytes()).hexdigest()==h,name
assert Path(bpy.data.filepath)==D/'scene.blend'
spec=json.loads((D/'spec.json').read_text(encoding='utf8'))
sc=bpy.context.scene;sc.render.resolution_percentage=100;sc.cycles.samples=10;sc.render.use_stamp=False
cam=sc.camera
for k in ['left_2','right_2','left_1040','right_1040']:
 a=spec['views'][k]
 for key,p in spec['poses'][a['pose']].items():
  o=bpy.data.objects[key];o.location=p['xyz'];o.rotation_mode='QUATERNION';o.rotation_quaternion=Matrix(p['R']).to_quaternion()
 cam.matrix_world=Matrix(a['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
 cam.data.lens=a['K'][0][0]*36/1920
 bpy.context.view_layer.update();sc.render.filepath=str(D/(k+'.png'));bpy.ops.render.render(write_still=True)

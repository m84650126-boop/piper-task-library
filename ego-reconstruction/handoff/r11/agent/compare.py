"""Camera-locked blind pairing. Freeze first, then render. Prior review views are kept under regression/ only."""
import os,sys,json,hashlib,secrets,datetime,zipfile
from pathlib import Path
A=Path(os.environ['A'])
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
n=int(os.environ['ROUND_ID']);k=sys.argv[-1];D=A/'rounds'/f'r{n}'/k
R=A/'results'/k;F=A/'audit'/f'r{n}'/k;F.mkdir(parents=True,exist_ok=True)
base=read(R/'base/spec.json');new=read(R/'repair/spec.json')
assert base['poses']==new['poses'] and base['bodies']==new['bodies'] and base['views']==new['views']
if sys.argv[1]=='seal':
 import numpy as np
 from scipy.spatial.transform import Rotation
 q=read(A/'evidence'/(k+'_cal.json'));o,M=map(np.array,base['axes']);views={}
 for j,state in enumerate(['start','end']):
  for eye in ['left','right']:
   v=base['views'][state+'_0_'+eye];c=q['T'][eye][v['index']];ref=np.array(v['T'])
   shift=ref[:3,3]-M.T@(c[1:4]-o)
   from reserve import schedule; i=schedule(k)[n-1][j];assert i not in q['train']+q['reserved']
   c=q['T'][eye][i];T=np.eye(4);T[:3,:3]=M.T@Rotation.from_quat(c[4:]).as_matrix();T[:3,3]=M.T@(c[1:4]-o)+shift
   views[str(j+1)+eye[0].upper()]=dict(T=T.tolist(),K=v['K'],frame=i,offset=shift.tolist())
 ids=['J','Q'];secrets.SystemRandom().shuffle(ids)
 files=list((D/'repair').glob('*.blend'))+list((D/'repair').glob('*.glb'))+list((D/'repair').glob('*.usdc'))+list((D/'repair/textures').glob('*.png'))
 files.extend([D/'repair/spec.json',D/'repair/physics.json',D/'repair/tests.json',A/'seed/next.json' if n==1 else A/f'queue/{k}_{n-1}.json',A/'evidence'/(k+'_cal.json'),A/'evidence'/(k+'_findings.json')])
 scripts=['protocol.json','constraints.py','render.py','design.py','usd9.py','stereo.py','cycle.py','compare.py','reserve.py',k+'.py','seed_'+k+'.py','woven.py','stage.sh','assess.py','rubric.md','regression.py','run_audit.sh','gate.py']
 if k=='shelf':scripts+=['stock.py','shelf_base.py','pads.py']
 else:scripts+=['cloth.py']
 scripts.extend(k+'_patch'+str(r)+'.py'for r in range(2,n+1))
 files.extend(A/'agent'/t for t in scripts)
 files.extend((D/'repair').glob('*.npz'))
 base_hashes={f:digest(R/'base'/f) for f in ['start.blend','end.blend','spec.json']}
 assert all(digest(p)==digest(D/'repair'/p.name)for p in (R/'repair').glob('*.blend'))
 frozen=dict(utc=stamp(),base=base_hashes,round=n,sealed={str(p.relative_to(A)):digest(p)for p in files},views=views,labels=dict(zip(ids,['base','repair'])))
 assert not (F/'freeze.json').exists()
 (F/'freeze.json').write_text(json.dumps(frozen,indent=2));(D/'locked').write_text(digest(F/'freeze.json'))
elif '-b' in sys.argv:
 import bpy
 from mathutils import Matrix
 f=read(F/'freeze.json')
 for path,h in f['sealed'].items():assert digest(A/path)==h,path
 for name,h in f['base'].items():assert digest(R/'base'/name)==h
 for code,variant in f['labels'].items():
  for j,state in enumerate(['start','end']):
   bpy.ops.wm.open_mainfile(filepath=str(R/variant/(state+'.blend')))
   s=bpy.context.scene;s.cycles.samples=10;s.cycles.seed=663;s.render.resolution_percentage=100
   for eye in ['left','right']:
    label=str(j+1)+eye[0].upper()
    for mode in (['audit','regression']if variant=='repair' else ['audit']):
     if mode=='regression'and j==1:continue
     v=f['views'][label] if mode=='audit' else base['views'][state+'_2_'+eye]
     p=(F/code if mode=='audit' else A/'evidence'/(k+f'_regression{n}'));p.mkdir(exist_ok=True,parents=True)
     s.camera.matrix_world=Matrix(v['T'])@Matrix.Diagonal((1.,-1.,-1.,1.));s.camera.data.lens=v['K'][0][0]*36/1920
     s.render.filepath=str(p/(label+'.png'));bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
else:
 import cv2
 f=read(F/'freeze.json')
 with zipfile.ZipFile(k+f'_pair{n}.zip','w')as z:
  z.write(F/'freeze.json',(F/'freeze.json').relative_to(A))
  for p in [F/'J',F/'Q',A/'evidence'/(k+f'_regression{n}')]:
   png=sorted(p.glob('*.png'));assert len(png)==(2 if p.parent!=F else 4)
   for path in png:
    x=cv2.imread(str(path));assert x.shape==(1456,1920,3)
    for suffix,y in [('',x),('_half',cv2.resize(x,(960,728),interpolation=3))]:
     dst=p/(path.stem+suffix+'.jpg');cv2.imwrite(str(dst),y,[1,98]);z.write(dst,dst.relative_to(A))
 print('PAIR',k,stamp())

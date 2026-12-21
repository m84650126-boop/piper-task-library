"""Windows CPU fallback for isolated R11 paired build. Use in a fresh work copy. No access to test references."""
import os,subprocess,shutil,sys,zipfile,json,time,hashlib
from pathlib import Path
from datetime import datetime,timezone
root=Path.cwd();lib=root.parent;k='shelf';n=int(os.environ['ROUND_ID'])
assert (root/'agent/compare.py').exists() and Path(os.environ['A']).resolve()==root
py=sys.executable
def stamp():return datetime.now(timezone.utc).isoformat()
def run(argv,env=None):
 print(stamp(),argv,flush=True)
 subprocess.run(argv,env=env,check=True)
def blender(job,*values):
 env=os.environ.copy();env['PYTHONPATH']=str(lib/'blender')
 run([os.environ['BLENDER_PY'],'-X','utf8','-B','agent/blender_cli.py',job,*values],env)
def cmd(path,*args):run([py,'-B','-X','utf8','agent/'+path+'.py',*args])
def write(name,s):Path(name).write_text(s,encoding='utf8')
D=root/f'rounds/r{n}/{k}';D.mkdir(exist_ok=True,parents=True)
d=root/'results'/k/'repair'
if sys.argv[1]=='build':
 assert not (D/'locked').exists()
 log=root/f'logs/{k}-r{n}.time';write(log,stamp()+'\n')
 if n>3:
  for name in ['start.blend','end.blend','spec.json']:
   shutil.copyfile(root/f'rounds/r{n-1}/{k}/repair'/name,root/'results'/k/'base'/name)
 cmd(k,'repair')
 blender('render',k,'repair','full')
 cmd('measure',k,'repair')
 cmd('usd9','repair',k)
 s=Path('agent/pads.py').read_text(encoding='utf8').replace("stage='release'","stage='repair'")
 write('pads_local.py',s);run([py,'-X','utf8','-B','pads_local.py'])
 shutil.copytree(d,D/'repair',dirs_exist_ok=True)
 write(log,log.read_text()+stamp()+'\n')
 print('READY',stamp())
elif sys.argv[1]=='audit':
 log=root/f'logs/{k}-audit{n}.time'
 if not (D/'locked').exists():
  write(log,stamp()+'\n');cmd('compare','seal',k)
 blender('compare','-b',k)
 cmd('compare','collect',k)
 cmd('regression',k,'regression'+str(n))
 write(log,log.read_text().splitlines()[0]+'\n'+stamp()+'\n')
 with zipfile.ZipFile(lib/f'{k}_assets{n}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for p in [*D.rglob('*'),root/f'logs/{k}-r{n}.time',log,root/f'evidence/{k}_regression{n}_check.json']:
   if p.is_file():z.write(p,p.relative_to(root))
 shutil.copy(root/f'{k}_pair{n}.zip',lib)
 print('PAIR_READY',stamp())

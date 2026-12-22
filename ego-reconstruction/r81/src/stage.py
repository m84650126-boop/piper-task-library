"""Create a clean isolated run from the public tree, private decision sidecars and authorized MCAPs."""
import os,json,shutil,sys,hashlib
from pathlib import Path as P
base=P(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,private):
 if root.exists():raise FileExistsError(root)
 if not __debug__:raise RuntimeError('enable Python assertions')
 index=json.loads((private/'manifest.json').read_text('utf8'))
 for n,h in index.items():
  f=(private/n).resolve()
  if not f.is_relative_to(private) or sha(f)!=h:raise ValueError('input mismatch: '+n)
 for k in ['source','books','toys','cup','sponge']:
  if 'input/'+k+'.mcap' not in index:raise KeyError(k)
 root.mkdir(parents=True)
 shutil.copytree(base/'src',root/'src',ignore=shutil.ignore_patterns('__pycache__'))
 for k in ['r6','r8','cup','sponge']:
  d=root/k
  for n in ['cache','evidence','input','logs','results','evaluation']:(d/n).mkdir(parents=True)
  if k in ['r6','r8']:
   shutil.copytree(base/'legacy'/k,d/'agent')
   for f in (private/k).glob('*.json'):shutil.copyfile(f,d/'agent'/f.name)
   shutil.copyfile(base/'rubric.md',d/'evaluation/rubric.md')
  else:shutil.copyfile(base/'src/protocol.json',d/'protocol.json')
  files={'r6':['source'],'r8':['books','toys']}.get(k,[k])
  for key in files:shutil.copyfile(private/'input'/(key+'.mcap'),d/'input'/(key+'.mcap'))
  (d/'input/origins.json').write_text(json.dumps({m:dict(sha256=index['input/'+m+'.mcap'])for m in files}))
 shutil.copytree(private/'patches',root/'patches')
 shutil.copyfile(private/'manifest.json',root/'inputs.json')
 shutil.copyfile(base/'environment.sh',root/'env.sh')
 (root/'input').mkdir()
 print('Stage complete. Set up the SAM checkpoint in input/large.pt, then run src/replay.sh.')
if __name__=='__main__':stage(P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve())

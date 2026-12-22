"""Local host adapter. Run from a private work directory. Each group sees only its own inbox."""
from pathlib import Path as P
import os,time,shutil,json,sys,secrets,hashlib
from concurrent.futures import ThreadPoolExecutor
def wait(f):
 for _ in range(7200):
  if f.exists():return
  time.sleep(.5)
 raise TimeoutError(f)
def load(f):return json.loads(f.read_text('utf-8-sig'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def packet(keys):
 group='group'+'-'.join(keys);o=root/group;d=P('inbox')/tag/group
 o.mkdir();d.mkdir(parents=True)
 shutil.copy(root/'rubric.md',d)
 for k in keys:shutil.copytree(root/k/'reference',d/k/'reference')
 print('Reference ready',d,flush=True)
 wait(d/'registered.flag')
 shutil.copy(d/'registration.md',o);reg=sha(o/'registration.md')
 (o/'precommit.json').write_text(json.dumps(dict(registration=reg)))
 paired=(root/keys[0]/'alternative').is_dir()
 labels=['X','Y']if paired else ['candidate']
 if paired and secrets.randbits(1):labels.reverse()
 (o/'allocation.json').write_text(json.dumps(labels))
 for k in keys:
  for label,folder in zip(labels,['candidate','alternative']):
   shutil.copytree(root/k/folder,d/k/label)
 (d/'grade.flag').write_text(reg)
 wait(d/'complete.flag')
 assert sha(d/'registration.md')==reg
 for label,name in zip(labels,['grading','alternative']):
  f=d/((label if paired else 'grading')+'.json');rec=load(f)
  assert rec['registration']==reg and set(rec['cases'])==set(keys)
  (o/(name+'.json')).write_text(json.dumps(rec),'utf8')
 shutil.copy(d/'review.md',o)
if __name__=='__main__':
 tag='r'+str(int(sys.argv[1]));root=P('audit')/tag
 keys=list(load(P('cases.json')));assert all(k.isalnum()for k in keys)
 groups=[keys[i:i+2]for i in range(0,len(keys),2)]
 with ThreadPoolExecutor(len(groups))as pool:list(pool.map(packet,groups))
 print('Reviews ready')

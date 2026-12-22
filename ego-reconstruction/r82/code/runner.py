"""Portable sequencer for a clean run or a review inbox. All external programs are operator supplied."""
import os,sys,subprocess,time,shutil,argparse,tempfile
from common82 import *
from iterate import blender,start
from collect import collect
def prepare():
 need(not P('runs').exists(),'use a fresh output directory')
 P('logs').mkdir(exist_ok=True)
 subprocess.run([sys.executable,'code/prepare.py'],check=True)
 subprocess.run([sys.executable,'code/fuse82.py'],check=True)
 for r in case_dirs():blender(r,'base','baseline')
 start(1)
def review(index,program=None):
 # Only reference images and rubric are supplied to the registration step.
 o=P('audit')/('r'+str(index));need(not (o/'feedback.json').exists(),'review already consumed')
 if program:
  with tempfile.TemporaryDirectory() as work:
   wd=P(work)
   shutil.copy(o/'rubric.md',wd)
   for scene in case_dirs():shutil.copytree(o/scene.name/'reference',wd/scene.name/'reference')
   subprocess.run([program,'register'],check=True,cwd=wd)
   h=sha(wd/'registration.md')
   for scene in case_dirs():shutil.copytree(o/scene.name/'candidate',wd/scene.name/'candidate')
   subprocess.run([program,'grade'],check=True,cwd=wd)
   need(sha(wd/'registration.md')==h,'altered registration')
   for f in ['registration.md','review.md','grading.json']:shutil.copyfile(wd/f,o/f)
 else:
  print('Waiting for a new independent review in',o,flush=True)
  while not (o/'complete.flag').exists():time.sleep(3)
 collect(index)
 return read(o/'feedback.json')['stop']
def resume():
 for i in range(1,read('code/protocol.json')['rounds']+1):
  o=P('audit')/('r'+str(i))
  if not o.exists():break
  for root in case_dirs():
   d=root/o.name;s=read(d/'seal.json');q=read(root/'split.json')
   need(sha(root/'split.json')==s['split']and q['protocol']==sha('code/protocol.json'),'split drift')
   for f,h in read(root/'training.json').items():need(sha(root/'dev'/f)==h,'training drift')
   for f,h in s['files'].items():need(sha(d/f)==h,'revision drift')
   for f,h in s['code'].items():
    if not (P('code')/f).exists()or sha(P('code')/f)!=h:print('Recorded code differs from working copy',i,f)
  if not (o/'feedback.json').exists():return i
  z=read(o/'feedback.json')
  for f,key in [('grading.json','grade'),('review.md','review'),('registration.md','reference'),('issues.json','issues')]:
   need(sha(o/f)==z[key],f+' altered')
  if z['stop']:return None
 need((P('audit')/('r'+str(read('code/protocol.json')['rounds']))/'feedback.json').exists(),'incomplete run, preserve and rerun separately')
 return None
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--adapter');parser.add_argument('--resume',action='store_true')
 args=parser.parse_args()
 if args.adapter:args.adapter=str(P(args.adapter).resolve(strict=True))
 if not args.resume:prepare()
 n=resume() if args.resume else 1
 if n is not None:
  for i in range(n,read('code/protocol.json')['rounds']+1):
   if review(i,args.adapter):break
 print('Finished. Read each feedback.json before using any candidate.')

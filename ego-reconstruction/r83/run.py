"""Launch from an isolated work directory. Only an operator-supplied reviewer receives the two packets."""
import sys,os,shutil,time,subprocess,tempfile,argparse
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent/'code'))
from common import *
from cycle import run,check_seal
from assess import assess
def prepare():
 need(not P('runs').exists() and not P('locked.json').exists(),'use fresh directory')
 need(P('audit/r0/issues.json').exists(),'need starting diagnosis')
 for tool in ['lock','align','observe','paths83']:subprocess.run([sys.executable,'-B','code/'+tool+'.py'],check=True)
def review(idx,adapter):
 d=P('audit')/('r'+str(idx))
 if adapter is None:
  print('Review inbox',d,flush=True)
  while not (d/'complete.flag').is_file():time.sleep(2)
  return
 with tempfile.TemporaryDirectory()as root:
  q=P(root);shutil.copyfile(d/'rubric.md',q/'rubric.md')
  for r in scenes():shutil.copytree(d/r.name/'reference',q/r.name/'reference')
  subprocess.run([adapter,'register'],cwd=q,check=True)
  sig=sha(q/'registration.md');save(q/'precommit.json',dict(registration=sig))
  for r in scenes():shutil.copytree(d/r.name/'candidate',q/r.name/'candidate')
  subprocess.run([adapter,'grade'],cwd=q,check=True)
  need(sig==sha(q/'registration.md')==read(q/'precommit.json')['registration'],'audit drift')
  for name in ['registration.md','review.md','grading.json','precommit.json']:shutil.copyfile(q/name,d/name)
def loop(resume,adapter):
 need(__debug__,'disable Python optimization')
 if not resume:prepare()
 for i in range(1,read('code/protocol.json')['rounds']+1):
  tag='r'+str(i);d=P('audit')/tag
  if P('rounds',tag+'.json').exists():
   need(resume and P('rounds',tag+'_ready.json').exists(),'preserve incomplete run and start in a new workspace')
   for r in scenes():check_seal(r,r/tag,tag)
  else:run(i)
  if (d/'feedback.json').exists():
   fb=read(d/'feedback.json')
   for f,k in [('registration.md','reference'),('review.md','review'),('grading.json','grade'),('issues.json','issues')]:need(sha(d/f)==fb[k],'review changed')
   if fb['stop']:break
   continue
  review(i,adapter)
  if assess(i):break
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--resume',action='store_true');a.add_argument('--adapter')
 opts=a.parse_args();loop(opts.resume,str(P(opts.adapter).resolve(strict=True))if opts.adapter else None)

"""Entry point for a clean R8.4 work directory."""
from pathlib import Path as P
import os,sys,subprocess
code=P('code').resolve()
sys.path.insert(0,str(code))
from common import *
def run(*cmd):subprocess.run([sys.executable,'-B',*cmd],check=True)
def main(action):
 env=os.environ
 env['PYTHONPATH']=str(code)+os.pathsep+env.get('PYTHONPATH','')
 if action=='setup':
  need(not any(r.exists()for r in scenes()),'start in a clean workspace')
  for k in ['logs','rounds','audit/r0']:P(k).mkdir(parents=True,exist_ok=True)
  save('audit/r0/issues.json',read('decisions.json')['start'])
  files=sorted(p for p in P('code').iterdir()if p.suffix in ['.py','.md','.json'])
  for name,group in [('algorithm',files),('detail',[P('code/detail.py'),P('code/paired.py')])]:
   P(name+'.lock').write_text(''.join(sha(f)+'  '+str(f)+'\n'for f in group))
  run('code/partition.py');run('code/sources.py','reserve')
  for mode in ['reference','new']:
   if mode=='reference':
    if not any(read(r/'split.json')['registered']for r in scenes()):continue
    run('code/previous.py')
   else:run('code/sources.py','decode')
   for step in ['depth','space']:run('code/'+step+'.py',mode)
 elif action=='start':run('code/drive.py','1')
 elif action=='next':run('code/assess.py',sys.argv[2])
 elif action=='repair':
  run('code/paired.py','2','build');run('code/paired.py','2','advance')
 elif action=='finish-pair':run('code/paired.py','3','grade')
 elif action=='diagnose':run('diagnose.py',*sys.argv[2:])
 else:raise ValueError('setup | start | next ROUND | repair | finish-pair | diagnose ROUND ...')
if __name__=='__main__':main(sys.argv[1])

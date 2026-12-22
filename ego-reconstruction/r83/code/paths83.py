from common import *
import subprocess
code=P(__file__).resolve().parent
def launch(name,cmd,env=None,cwd=None):
 P('logs').mkdir(exist_ok=True)
 with open('logs/'+name,'w')as stream:
  subprocess.run([str(s)for s in cmd],env=env,cwd=cwd,stdout=stream,stderr=subprocess.STDOUT,check=True)
def blender(root,tag,phase):
 launch(root.name+'_'+tag+'_'+phase,[os.getenv('BLENDER','/opt/blender/blender'),'-b','-t','7','--factory-startup','--python-exit-code','15','-P',code/'mesh.py','--',root.resolve(),tag,phase])
def simulate(root,tag):
 env=dict(os.environ);env['PYTHONPATH']=env.get('SIM_DIR','')
 launch(root.name+'_'+tag+'_newton',[os.getenv('SIM_PY','/opt/conda/bin/python'),'-B',code/'physics.py'],env,root/tag)
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(2)as p:list(p.map(lambda r:blender(r,'comparison','anchor'),scenes()))
 print('anchor_ready',now())

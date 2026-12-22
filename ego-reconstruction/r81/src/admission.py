"""Fail closed with the original R18.1 decision logic. Validation never optimizes the submitted worlds."""
import sys,hashlib,json
from pathlib import Path
import numpy as np
import gates
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(root,report,blind=None):
 policy=Path(__file__).with_name('policy.json')
 t=read(policy);assert t['version']=='R18.1'
 output=dict(policy=sha(policy),code=sha(Path(gates.__file__)),cases={})
 for key,a in report['novel'].items():
  d=root/key
  evidence=read(d/'state.json')
  assert sha(d/'world.json')==evidence['world']==a['selection']['binding']['world']
  for f,h in [('scene.blend',a['selection']['binding']['mesh']),('state.json',a['selection']['state']),('traces.npz',evidence['trace']),('physics.usdc',evidence['usd'])]:
   if sha(d/f)!=h:raise ValueError('unexpected change '+str(d/f))
  tr=np.load(d/'traces.npz')
  delta=float(1000*np.linalg.norm(tr['rest240'][-1,:,:3]-tr['rest480'][-1,:,:3],axis=-1).max())
  labels=evidence['labels'];assert len(labels)==len(read(d/'world.json')['bodies'])
  for i,k in enumerate(labels):
   if abs((tr[k][:,i,2]-tr[k][0,i,2]).max()*1000-evidence['tests'][k]['rise_mm'])>.001:raise ValueError('rise changed')
  physical=dict(assembly_verified=False,contacts_verified=False,parameter_evidence=False,passive_verified=all(evidence['tests'][k]['ok'] for k in ['rest240','rest480']),step_delta_mm=delta,independent_response=False)
  frames=sorted(set(int(h['view'].split('_')[1])for h in a['held']))
  assert set(frames)<=set(a['reserved'])
  visual=dict(fit_frames=a['train'],frames=[dict(frame=i)for i in frames])
  if blind:
   b=blind[key]
   if b['mesh']!=sha(d/'scene.blend')or b['state']!=sha(d/'state.json'):raise ValueError('stale review')
   visual.update(blind_review_pass=b['pass'],appearance_pass=b['appearance_pass'])
  vp=gates.visual(visual,t['visual']);pp=gates.physical(physical,t['physical'],'rigid')
  output['cases'][key]=dict(visual=vp,physical=pp,delta_rest_mm=delta,scope='step convergence only for passive trial. Rigid proxies only.',release=vp['status']=='PASS'and pp['status']=='PASS')
 return output
if __name__=='__main__':
 if not __debug__:raise RuntimeError('assertions required')
 root=Path(sys.argv[1]);review=root/'blind/outcome.json'
 result=check(root/'assets',read(root/'diagnostics/summary.json'),read(review) if review.exists()else None)
 (root/'admission.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')

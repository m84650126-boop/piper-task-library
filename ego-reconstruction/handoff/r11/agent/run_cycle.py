"""Resume the feedback loop in a Linux reconstruction workspace. Review and model-revision events are consumed by the host Astra session."""
import subprocess,sys,time,json,os,argparse
from coordinator import advance,emit,A,read,require,sealed,sha
def command(args):
 subprocess.run(args,cwd=A,check=True)
def run(watch=False):
 while True:
  x=advance()
  if x['passed']:return 0
  waiting=[]
  for k,job in x['pending'].items():
   st=job['state']
   if st=='insufficient_fresh_views':return 3
   n=job['round'];f=A/f'audit/r{n}'/k
   if st=='reserve':
    command([sys.executable,'-B','agent/reserve.py',str(n),k]);st='pre_register'
   if st=='pre_register':
    waiting.append(dict(role='independent_reference',scene=k,round=n,inputs=['agent/rubric.md','agent/assess.py',str(f.relative_to(A)/'reference')],expect='ref_seal.txt'))
    continue
   if st=='render':
    sealed(A,f/'ref_seal.txt')
    if n>1:
     q=A/f'queue/{k}_{n-1}.json'
     require(read(q)[k]['action']=='revise','cannot rebuild accepted scene')
     patch=A/'agent'/f'{k}_patch{n}.py'
     if not patch.exists():
      waiting.append(dict(role='reconstruct',scene=k,round=n,inputs=[str(q.relative_to(A))],expect=patch.name))
      continue
    command(['bash','agent/stage.sh',str(n),k])
    command(['bash','agent/run_audit.sh',str(n),k])
    st='await_review'
   if st=='await_review':
    waiting.append(dict(role='paired_blind_review',scene=k,round=n,inputs=['agent/rubric.md','agent/assess.py',*[str(f.relative_to(A)/v) for v in ['J','Q','reference','ref_seal.txt','ref.md','ref.tsv']]],expect='score_seal.txt'))
  print(json.dumps(waiting,ensure_ascii=False),flush=True)
  emit(A/'requests.json',waiting)
  if not watch:return 2
  time.sleep(12)
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--watch',action='store_true')
 sys.exit(run(ap.parse_args().watch))

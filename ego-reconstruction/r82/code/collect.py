"""Validate a human/model review and run the unmodified dual gates. Only severity maps feed proposals."""
from common82 import *
from iterate import utc,start
import gates,numpy as np
def validate(rec):
 scores,views=rec['scores'],rec['views']
 need(len(scores)==6 and len(views)==4,'rubric shape')
 need(all(type(x)in [int,float]and 0<=x<=100 for x in scores+views),'invalid score')
 need(type(rec['major'])is int and rec['major']>=0 and type(rec['sufficient'])is bool,'missing evidence flag')
 total=sum(a*b for a,b in zip(scores,[25,20,15,10,15,15]))/100
 return total,bool(rec['sufficient']and total>=85 and scores[0]>=90 and min(scores[1:])>=75 and min(views)>=70 and rec['major']==0)
def collect(index):
 tag='r'+str(index);d=P('audit')/tag;g=read(d/'grading.json');cfg=read('code/policy.json')
 need(sha(d/'registration.md')==g['registration'].lower(),'registration drift')
 metrics=read('rounds/'+tag+'_metrics.json')
 need(set(g['cases'])==set(metrics),'missing candidate')
 need(sha(d/'rubric.md')==sha('code/rubric.md'),'rubric mismatch')
 out=dict(time=utc(),grade=sha(d/'grading.json'),reference=g['registration'],review=sha(d/'review.md'),policy=sha('code/policy.json'),cases={})
 issues=[]
 for name,rec in g['cases'].items():
  total,passed=validate(rec);root=P('runs')/name;candidate=root/tag;meta=metrics[name];q=read(root/'split.json')
  seal=read(candidate/'seal.json');need(sha(candidate/'seal.json')==meta['seal'] and sha(root/'split.json')==seal['split'],'seal drift')
  for n,h in seal['files'].items():need(sha(candidate/n)==h,'evidence drift')
  for j,v in enumerate(meta['views']):
   for kind in ['candidate','reference']:need(sha(d/name/kind/(str(j+1)+'.jpg'))==v[kind+'_jpeg'],'changed review packet')
   need(v['render']==sha(candidate/(v['eye']+'_'+str(v['frame'])+'.png')),'render mismatch')
  frame_ids=sorted(set(v['frame']for v in meta['views']));need(frame_ids==sorted(q['groups'][index-1]),'swapped view')
  tr=np.load(candidate/'traces.npz');s=read(candidate/'state.json')
  need(sha(candidate/'world.json')==s['world']and s['trace']==sha(candidate/'traces.npz')and s['usd']==sha(candidate/'physics.usdc'),'physics drift')
  delta=float(np.linalg.norm(tr['rest480'][-1,:,:3]-tr['rest240'][-1,:,:3],axis=-1).max()*1000)
  physical=dict(assembly_verified=False,parameter_evidence=False,contacts_verified=False,independent_response=False,step_delta_mm=delta,passive_verified=all(s['tests'][k]['ok']for k in ['rest480','rest240']))
  visual=dict(fit_frames=q['train'],frames=[dict(frame=i)for i in frame_ids],blind_review_pass=passed,appearance_pass=passed)
  vp=gates.visual(visual,cfg['visual']);pp=gates.physical(physical,cfg['physical'],'rigid')
  out['cases'][name]=dict(total=total,rubric_pass=passed,solver=s['all_pass'],delta_passive_mm=delta,visual=vp,physical=pp,submitted=meta['seal'],release=bool(passed and s['all_pass'] and vp['status']=='PASS' and pp['status']=='PASS'))
  issues.append(rec['issues'])
  print(tag,name,round(total,3),passed,vp['status'],pp['status'],flush=True)
 out['stop']=all(v['release']for v in out['cases'].values())
 save(d/'issues.json',issues);out['issues']=sha(d/'issues.json');save(d/'feedback.json',out)
 if not out['stop'] and index<read('code/protocol.json')['rounds']:start(index+1)
if __name__=='__main__':collect(int(sys.argv[1]))

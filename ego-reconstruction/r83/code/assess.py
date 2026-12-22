from cycle import *
def validate(rec):
 scores,views=rec['scores'],rec['views']
 need(len(scores)==6 and len(views)==4,'rubric shape')
 need(all(type(x)in [int,float]and 0<=x<=100 for x in scores+views),'invalid score')
 need(type(rec['major'])is int and rec['major']>=0 and type(rec['sufficient'])is bool,'missing evidence flag')
 total=sum(a*b for a,b in zip(scores,[25,20,15,10,15,15]))/100
 return total,bool(rec['sufficient']and total>=85 and scores[0]>=90 and min(scores[1:])>=75 and min(views)>=70 and rec['major']==0)
def assess(i):
 tag='r'+str(i);o=P('audit')/tag;g=read(o/'grading.json')
 need(not(o/'feedback.json').exists() and g['registration']==sha(o/'registration.md')==read(o/'precommit.json')['registration'],'registration drift')
 need(sha('code/rubric.md')==sha(o/'rubric.md'),'rubric')
 meta=read('rounds/'+tag+'_metrics.json');cfg=read('code/policy.json')
 need(set(g['cases'])==set(meta)==set(r.name for r in scenes()),'missing reviews')
 out=dict(cases={},grade=sha(o/'grading.json'),reference=g['registration'],review=sha(o/'review.md'),policy=sha('code/policy.json'))
 issues=[]
 for r in scenes():
  d=r/tag;check_seal(r,d,tag);q=check(r);v=meta[r.name];rec=g['cases'][r.name]
  need(v['seal']==sha(d/'seal.json'),'manifest')
  need([(x['frame'],x['eye'])for x in v['views']]==views(q['groups'][i-1]),'unexpected holdout')
  for j,x in enumerate(v['views'],1):
   name=x['eye']+'_'+str(x['frame'])
   for k in ['candidate','reference']:need(sha(o/r.name/k/(str(j)+'.jpg'))==x[k],'image replaced')
   for k,path in [('hybrid',d/(name+'.png')),('mesh',d/(name+'_mesh.png')),('visibility',r/'comparison'/(name+'_mask.png')),('weight',d/(name+'_weight.png')),('anchor',r/'comparison'/(name+'.png'))]:need(sha(path)==x[k],'changed render')
  total,passed=validate(rec);issues.append(rec['issues'])
  vgate=gates.visual(dict(fit_frames=q['train'],frames=[dict(frame=f)for f in q['groups'][i-1]],blind_review_pass=passed,appearance_pass=passed),cfg['visual'])
  tr=np.load(d/'traces.npz');s=read(d/'state.json');delta=float(np.linalg.norm(tr['rest480'][-1,:,:3]-tr['rest240'][-1,:,:3],axis=-1).max()*1000)
  pgate=gates.physical(dict(assembly_verified=False,parameter_evidence=False,contacts_verified=False,independent_response=False,step_delta_mm=delta,passive_verified=all(s['tests'][k]['ok']for k in ['rest240','rest480'])),cfg['physical'],'rigid')
  ok=bool(passed and s['all_pass']and vgate['status']=='PASS'and pgate['status']=='PASS')
  out['cases'][r.name]=dict(total=total,rubric_pass=passed,visual=vgate,physical=pgate,delta_passive_mm=delta,solver=s['all_pass'],release=ok)
  print(tag,r.name,total,passed,ok)
 policy(i,issues)
 save(o/'issues.json',issues);out.update(issues=sha(o/'issues.json'),time=now(),stop=all(z['release']for z in out['cases'].values()))
 save(o/'feedback.json',out);return out['stop']
def advance(i):
 stop=assess(i)
 if not stop and i<read('code/protocol.json')['rounds']:run(i+1)
if __name__=='__main__':advance(int(sys.argv[1]))

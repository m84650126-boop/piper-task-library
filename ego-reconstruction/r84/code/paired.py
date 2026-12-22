"""A pre-sealed supplemental branch triggered by prior aggregate failures, scored on the same third group."""
import drive,assess,detail
from drive import *
def paired(i):
 subprocess.run(['sha256sum','--quiet','-c','detail.lock'],check=True)
 original=drive.predict
 layers={}
 for r in scenes():
  e=r/'detail';cfg=read(e/'support.json')
  need(sha(e/'details.npz')==cfg['sha'],'detail drift')
  layers[r.name]=cfg
 save('rounds/repair.json',dict(time=now(),lock=sha('detail.lock'),layers=layers,reason='aggregate blur and occlusion'))
 record={};state={}
 @torch.no_grad()
 def branch(r,d,q,p,st,k,example=False):
  whole=original(r,d,q,p,st,k,example)
  if int(k.split('_')[-1])not in q['groups'][i-1]:return whole
  if r.name not in state:
   state.clear();u=np.load(r/'detail/details.npz');state[r.name]=(u['samples'],u['poses'])
  a,weight=detail.render(r,d,q,st,k,whole[0],state[r.name])
  f=r/'detail'/(k+'.png');write(f,a)
  directory=P('audit')/d.name/r.name/'alternative';directory.mkdir(exist_ok=True)
  cur=record.setdefault(r.name,{})
  alt=directory/(str(len(cur)+1)+'.jpg');thumb(alt,a)
  if q['registered']:
   raw=cv2.imread(str(r/'comparison'/(k+'_mask.png')),-1)
   need(not np.any((raw[:,:,0]>32760)&np.any(a!=whole[0],2)),'protected pixels')
  cur[k]=dict(file=sha(f),alternative=sha(alt),applied=weight,time=now())
  save(r/'detail/predictions.json',cur);return whole
 drive.predict=branch
 try:drive.run(i)
 finally:drive.predict=original
 tag='r'+str(i);scores={}
 for r in scenes():
  q=guard(r);group=rays(q,q['groups'][i-1]);real=fetch(r,group);tests=[]
  for f,e in group:
   k=e+'_'+str(f);im=cv2.imread(str(r/'detail'/(k+'.png')))
   valid=np.ones(im.shape[:2],bool)
   if q['registered']:valid=cv2.imread(str(r/'comparison'/(k+'_mask.png')),-1)[:,:,0]<32760
   tests.append(compare(real[f,e],im,None,valid))
   record[r.name][k]['metrics']=tests[-1]['full']
  scores[r.name]=dict(views=record[r.name],summary=summary(tests))
 save('rounds/paired.json',scores)
def assessment(i):
 o=P('audit')/('r'+str(i));out={};info=read('rounds/paired.json')
 for pair in sorted(a for a in o.iterdir()if (a/'alternative.json').exists()):
  alt=read(pair/'alternative.json')
  need(alt['registration']==sha(pair/'registration.md'),'same registration')
  for k,rec in alt['cases'].items():
   need(k not in out and k in info,'unknown review')
   for j,x in enumerate(info[k]['views'].values(),1):need(sha(o/k/'alternative'/f'{j}.jpg')==x['alternative'],'replaced candidate')
   score,passed=assess.validate(rec,len(info[k]['views']))
   out[k]=dict(total=score,rubric_pass=passed,grading=rec,release=False)
 need(set(out)==set(info),'incomplete blind comparison')
 save(o/'paired_feedback.json',out);assess.assess(i)
if __name__=='__main__':
 i=int(sys.argv[1])
 if sys.argv[2]=='advance':
  if not assess.assess(i):paired(i+1)
 elif sys.argv[2]=='grade':assessment(i)
 elif sys.argv[2]=='build':
  for r in scenes():
   d=r/'detail';d.mkdir();detail.build(r,d)

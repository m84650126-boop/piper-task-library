"""One round: reconstruct, compare development costs, seal selection, predict, only then decode test RGB."""
from predict import *
from sources import fetch
import tarfile
def ballot(tag):
 old=read('champion.json')if P('champion.json').exists()else {}
 for reg in [True,False]:
  group='anchor'if reg else 'transfer'
  rows={r.name:read(r/tag/'development.json') for r in scenes()if guard(r)['registered']==reg}
  if not rows:continue
  prev=old.get(group,{}).get('costs',{})
  if not prev and reg:prev={k:v['anchor']['objective']for k,v in rows.items()}
  best=select(rows,prev)
  old[group]=dict(label=tag if best else old.get(group,{}).get('label','R8.3'if reg else None),costs={k:v['objective']for k,v in rows.items()}if best else prev,chosen=best,candidates=rows)
 save('rounds/'+tag+'_decision.json',old);save('champion.json',old)
def held(r,tag,i,o):
 q=guard(r);d=r/tag;s=verify(r,d);params=load_state(d);group=rays(q,q['groups'][i-1])
 for c in ['candidate','reference']:(o/r.name/c).mkdir(parents=True)
 info=[];tests=[]
 for j,(f,e)in enumerate(group,1):
  k=e+'_'+str(f);im,rec,base,v,weights=predict(r,d,q,s['params'],params,k)
  path=d/(k+'.png');mask=d/(k+'_weight.png')
  write(path,im);write(mask,weights)
  cand=o/r.name/'candidate'/f'{j}.jpg';thumb(cand,im)
  rec.update(frame=f,eye=e,candidate=sha(cand),hybrid=sha(path),weight=sha(mask))
  if base is not None:rec['anchor']=sha(r/'comparison'/(k+'.png'));thumb(d/f'prior{j}.jpg',base)
  info.append(rec)
 save(d/'predicted.json',dict(time=now(),views=info,seal=sha(d/'seal.json')))
 real=fetch(r,group)
 for j,((f,e),rec)in enumerate(zip(group,info),1):
  k=e+'_'+str(f);ref=o/r.name/'reference'/f'{j}.jpg'
  im=cv2.imread(str(d/(k+'.png')));gt=real[f,e];thumb(ref,gt);rec['reference']=sha(ref)
  base=None;valid=np.ones(im.shape[:2],bool)
  if q['registered']:
   base=cv2.imread(str(r/'comparison'/(k+'.png')));valid=cv2.imread(str(r/'comparison'/(k+'_mask.png')),-1)[:,:,0]<32760
  rec['metrics']=compare(gt,im,base,valid);tests.append(rec['metrics'])
 print(r,tag,'scored',now(),flush=True)
 return dict(views=info,summary=summary(tests),strict=q['strict'],seal=sha(d/'seal.json'),time=now())
def run(i):
 tag='r'+str(i);feed=P('audit')/('r'+str(i-1))/'issues.json';p=policy(i,read(feed));o=P('audit')/tag
 need(not o.exists(),'review already exists')
 if i>1:need(read(feed.parent/'feedback.json')['issues']==sha(feed),'feedback drift')
 subprocess.run(['sha256sum','--quiet','-c','algorithm.lock'],check=True)
 o.mkdir();shutil.copy('code/rubric.md',o)
 save('rounds/'+tag+'.json',dict(start=now(),p=p,previous=sha(feed)))
 for r in scenes():
  d=r/tag;seal(r,d,p);dev(r,d);torch.cuda.empty_cache()
 ballot(tag)
 result={r.name:held(r,tag,i,o)for r in scenes()}
 save('rounds/'+tag+'_metrics.json',result)
 with tarfile.open(tag+'.tgz','w:gz')as t:t.add(o,arcname=tag)
 save('rounds/'+tag+'_ready.json',dict(time=now(),packet=sha(tag+'.tgz'),scores=sha('rounds/'+tag+'_metrics.json')))
 print('ready',tag,now(),flush=True)
if __name__=='__main__':run(int(sys.argv[1]))

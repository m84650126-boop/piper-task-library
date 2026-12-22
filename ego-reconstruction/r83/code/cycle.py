"""One common policy, blind feedback inbox and write-once releases."""
from common import *
from paths83 import code,blender,simulate
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np,subprocess,tarfile
from hybrid import compose,scores,summary
from reflectance import colour_maps
import gates
cv2.setNumThreads(2)
fields=('blur','ghost','reflectance','occlusion','structure','materials')
def policy(index,items):
 need(items and all(set(rec)==set(fields)and all(type(i)is int and 0<=i<=3 for i in rec.values())for rec in items),'severity only')
 m={k:max(x[k]for x in items)for k in fields}
 b,g,r,o,s,c=[m[k]/3 for k in fields];j=index-1
 return dict(round=index,issues=m,stride=3 if index==1 or b+o<.4 else 2,
  steps=int(110+40*b+24*j+16*o),inverse=.16+.20*r+.055*j,clarity=.12+.22*b+.17*j*b,
  blend=float(np.clip(.48+.13*r-.105*j*b+.07*g,.25,.75)),ghost=.52+.34*g,fill=.2+.07*c+.045*j*r,
  # Structure risk increases demand for corroboration at depth discontinuities.
  depth_factor=1.-.10*s*j)
def check(root):
 q=read(root/'split.json');need(sha(root/'split.json')==read('locked.json')[root.name] and sha('code/protocol.json')==q['protocol'],'split drift')
 need(q['anchor']==sha(root/'anchor/seal.json'),'anchor drift')
 for f,x in read(root/'anchor/seal.json')['files'].items():need(x==sha(root/'anchor'/f),'anchor changed')
 for f,x in read((root/'anchor').resolve().parent/'training.json').items():need(x==sha(root/'dev'/f),'input drift')
 need(sha(root/'alignment.json')==read(root/'cache/done.json')['alignment'],'BA changed')
 return q
def product(root,tag,p):
 from gaussian import train
 q=check(root);d=root/tag;d.mkdir(exist_ok=False)
 train(root,d,p);colour_maps(root,d,p)
 with ThreadPoolExecutor(2)as e:
  f=e.submit(simulate,root,tag);blender(root,tag,'build');f.result()
def evaluate(root,tag,p):
 from gaussian import load
 q=read(root/'split.json');d=root/tag;state=load(d/'gaussians.npz');logs=[];ms=[]
 for i in q['dev']:
  name='left_'+str(i)
  logs.append(compose(root,d,q['cameras'][name],name,state,p))
  ms.append(scores(root,d,name,cv2.imread(str(root/'dev'/(name+'.png')))))
 need(sum(v['splat_fraction']for v in logs)>.01 and not any(v['moving_pixels_edited']for v in logs),'inactive splat or moving surface leak')
 s=read(d/'state.json')
 for k,f in [('world','world.json'),('usd','physics.usdc'),('trace','traces.npz')]:need(s[k]==sha(d/f),'physics binding')
 save(d/'dev.json',dict(views=logs,scores=ms,summary=summary(ms)))
 print(root,tag,'development',summary(ms),'splat',np.mean([v['splat_fraction']for v in logs]))
 save(d/'seal.json',dict(time=now(),split=sha(root/'split.json'),pose=sha(root/'alignment.json'),policy=sha('rounds/'+tag+'.json'),files={a.name:sha(a)for a in d.iterdir()if a.is_file()},code={a.name:sha(a)for a in code.iterdir()if a.suffix in ['.py','.md','.json']}))
def check_seal(root,d,tag):
 h=read(d/'seal.json')
 need(sha(root/'split.json')==h['split']and sha(root/'alignment.json')==h['pose']and sha('rounds/'+tag+'.json')==h['policy'],'manifest drift')
 for n,x in h['code'].items():need(sha(code/n)==x,'changed code '+n)
 for n,x in h['files'].items():need(sha(d/n)==x,'output drift '+n)
def choose(tag):
 prior=read('champion.json')['tag']if P('champion.json').exists()else 'anchor'
 cmp={};ok=True
 for root in scenes():
  cur=read(root/tag/'dev.json')['summary']
  old=cur['anchor']if prior=='anchor'else read(root/prior/'dev.json')['summary']['hybrid']
  a=old['objective'];b=cur['hybrid']['objective'];cmp[root.name]=[a,b]
  ok=ok and b<=a*1.03 and read(root/tag/'state.json')['all_pass']
 ok=ok and sum(b-a for a,b in cmp.values())<0
 value=dict(tag=tag if ok else prior,proposal=tag,previous=prior,promoted=ok,objectives=cmp,time=now())
 save('rounds/'+tag+'_decision.json',value);save('champion.json',value);print(value)
def packet(root,tag,p):
 from gaussian import load
 q=read(root/'split.json');d=root/tag;state=load(d/'gaussians.npz');check_seal(root,d,tag)
 group=q['groups'][p['round']-1];frames=views(group);items=[];ms=[];capture={}
 for i,e in frames:
  n=e+'_'+str(i);items.append(compose(root,d,q['cameras'][n],n,state,p))
 need(not any(v['moving_pixels_edited']for v in items),'moving pixel override')
 # All candidate views rendered before any reference can be retrieved.
 for e,path in read(root/'private.json').items():
  need(sha(path)==q['streams'][e],'stream changed')
  v=cv2.VideoCapture(path)
  for i in range(max(group)+1):
   need(v.grab(),'short stream')
   if (i,e)in frames:capture[(i,e)]=v.retrieve()[1]
  v.release()
 for j,(i,e)in enumerate(frames):
  name=e+'_'+str(i);v=items[j];v.update(eye=e);ref=capture[i,e];file=name+'.png'
  pred=cv2.imread(str(d/file));need(ref.shape==pred.shape,'camera mismatch')
  ms.append(scores(root,d,name,ref))
  for k,path in [('hybrid',d/file),('mesh',d/(name+'_mesh.png')),('visibility',root/'comparison'/(name+'_mask.png')),('weight',d/(name+'_weight.png')),('anchor',root/'comparison'/file)]:v[k]=sha(path)
  v['reference_raw']=hashlib.sha256(ref.tobytes()).hexdigest()
  for k,im in [('reference',ref),('candidate',pred)]:
   t=P('audit')/tag/root.name/k/(str(j+1)+'.jpg');t.parent.mkdir(exist_ok=True,parents=True)
   need(cv2.imwrite(str(t),cv2.resize(im,None,fx=.625,fy=.625,interpolation=3),[1,95]),'save review')
   v[k]=sha(t)
 check_seal(root,d,tag)
 return dict(seal=sha(d/'seal.json'),views=items,scores=ms,summary=summary(ms))
def run(i):
 conf=read('code/protocol.json');need(1<=i<=conf['rounds'],'budget')
 tag='r'+str(i);d=P('rounds');d.mkdir(exist_ok=True)
 prior=P('audit')/('r'+str(i-1))/'issues.json'
 if i>1:
  last=read(prior.with_name('feedback.json'));need(sha(prior)==last['issues'] and not last['stop'],'feedback changed')
 need(not (d/(tag+'.json')).exists(),'immutable version exists')
 p=policy(i,read(prior));p.update(start=now(),prior=sha(prior));save(d/(tag+'.json'),p);print('START',p)
 with ThreadPoolExecutor(2)as e:
  jobs=[e.submit(product,r,tag,p)for r in scenes()]
  for j in jobs:j.result()
 for r in scenes():evaluate(r,tag,p)
 choose(tag)
 with ThreadPoolExecutor(2)as e:list(e.map(lambda r:blender(r,tag,'test'),scenes()))
 o=P('audit')/tag;o.mkdir(exist_ok=False,parents=True);shutil.copyfile('code/rubric.md',o/'rubric.md')
 results={r.name:packet(r,tag,p)for r in scenes()}
 save(d/(tag+'_metrics.json'),results)
 with tarfile.open(tag+'.tgz','w:gz')as tar:tar.add(o,arcname=tag)
 save(d/(tag+'_ready.json'),dict(time=now(),hash=sha(tag+'.tgz')))
 print('READY',tag,now())
if __name__=='__main__':run(int(sys.argv[1]))

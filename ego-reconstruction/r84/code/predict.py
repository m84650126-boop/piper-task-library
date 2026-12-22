"""Render novel cameras without any target pixels. Fixed proxy geometry protects interactive parts."""
from light import *
from metrics import visibility,frame_metrics,summary
from proposal import policy,select
import subprocess
def write(path,im):need(cv2.imwrite(str(path),im,[16,1]if path.suffix=='.png'else[1,95]),'save failed')
def thumb(path,im):
 w=min(1056,im.shape[1]);write(path,cv2.resize(im,(w,round(im.shape[0]*w/im.shape[1])),interpolation=3))
def sim(r,d):
 a=read(r/'anchor/world.json')
 a['appearance_binding']={k:sha(d/k)for k in ['space.ply','radiance.npz','geometry.npz']}
 save(d/'world.json',a);env=dict(os.environ);env['PYTHONPATH']=env['SIM_DIR']
 with open(d/'simulation.log','w')as log:
  subprocess.run([env.get('SIM_PY','/opt/conda/bin/python'),'-B',str(P('code/physics.py').resolve())],env=env,cwd=d,check=True,stdout=log,stderr=subprocess.STDOUT)
 s=read(d/'state.json')
 for k,f in [('world','world.json'),('usd','physics.usdc'),('trace','traces.npz')]:need(s[k]==sha(d/f),'simulation')
 return s['all_pass']
def seal(r,d,p):
 q=guard(r);d.mkdir();fuse(r,d,p);fit(r,d,p)
 safe=sim(r,d)if q['registered']else None
 save(d/'seal.json',dict(time=now(),params=p,split=sha(r/'split.json'),source=sha('algorithm.lock'),simulation=safe,files={f.name:sha(f)for f in d.iterdir()if f.is_file()}))
def verify(r,d):
 s=read(d/'seal.json')
 need(s['split']==sha(r/'split.json') and s['source']==sha('algorithm.lock'),'seal')
 for f,h in s['files'].items():need(sha(d/f)==h,'modified asset '+f)
 return s
def u8(x):return np.clip(x+.5,0,255).astype('uint8')
@torch.no_grad()
def predict(r,d,q,p,state,k,example=False):
 w,h=q['wh'];cam=q['cameras'][k];T,K=gpu(cam['T']),gpu(cam['K'])
 def run(mult=1.,flat=False,key=None):
  st=list(state);st[3]=st[3]*mult
  rgbd,alpha=forward(st,T,K,w,h,True,flat,key)
  rgbd=rgbd[0].cpu().numpy();a=alpha[0,:,:,0].cpu().numpy()
  need(np.isfinite(rgbd).all()and np.isfinite(a).all(),'prediction')
  return rgbd[:,:,2::-1]*255/np.maximum(.02,a[:,:,None]),a,rgbd[:,:,3]
 col,a,depth=run()
 coarse,ac,dc=run(p['spread'])
 # Two footprints of the same geometry. No stretching from source photos.
 reliable=(a>.09)&(depth>.08)
 cf=np.where(reliable,np.clip(a*4,0,1),0)[:,:,None]
 gs=col*cf+coarse*(1-cf)
 conf=np.maximum(a,np.minimum(ac*.61,.6));z=np.where(reliable,depth,dc)
 support=(conf>p['floor'])&(z>.08)
 protected=region=np.zeros((h,w),bool);base=None
 if q['registered']:
  rec=read(r/'reference.json')['hashes']
  def prior(s):
   f=r/'comparison'/(k+s+'.png');need(sha(f)==rec[f.name],'comparison drift');return cv2.imread(str(f),-1)
  base=prior('');raw=prior('_mask');region,Z=visibility(raw,len(read(r/'surfaces.json')))
  protected=cv2.dilate((raw[:,:,0]>32760).astype('uint8'),np.ones((5,5),'uint8'))>0
  # Reject geometry behind visible opaque surfaces. Nearer, well-supported detail can occlude the old envelope.
  visible=(Z<.065)|(z<Z+.026+.025*Z)
  weight=np.where(support&visible&~protected,np.clip((conf-p['floor'])*3.5,0,1)*p['mix'],0.)
  weight=np.minimum(weight,cv2.GaussianBlur(weight,(5,5),1.1)*1.2)
  result=u8(base+(gs-base)*weight[:,:,None])
  edits=int(np.count_nonzero(np.any(base!=result,2)&protected))
 else:
  weight=support.astype('f');edits=0
  result=u8(np.where(support[:,:,None],gs,43.))
 need(edits==0,'dynamic overwrite')
 record=dict(supported=float(support.mean()),effective=float((weight>.01).mean()),outside=float(((weight>.01)&~region).mean()),unknown=float((~support).mean()),protected=float(protected.mean()),edits=edits)
 if example:
  flat=run(flat=True)[0];key=state[-1].clone();key[:3]*=-1
  relit=run(key=key)[0];mask=a>.45
  if mask.any():record.update(relight_change=float(abs(relit-col)[mask].mean()),shade_change=float(abs(flat-col)[mask].mean()))
  for name,img in [('flat',flat),('solved',col),('relit',relit)]:thumb(d/(name+'.jpg'),u8(np.where(mask[:,:,None],img,43.)))
 return result,record,base,~protected,u8(weight*255)
def compare(gt,im,base,valid):
 need(gt.shape==im.shape,'camera shape')
 x={'full':frame_metrics(gt,im,valid)}
 if base is not None:x['anchor']=frame_metrics(gt,base,valid)
 return x
def dev(r,d):
 q=guard(r);s=verify(r,d);state=load_state(d);tests=[]
 for j,f in enumerate(q['dev']):
  k='left_'+str(f);im,rec,base,valid,_=predict(r,d,q,s['params'],state,k,j==0)
  gt=cv2.imread(str(r/'dev'/(k+'.png')))
  tests.append(compare(gt,im,base,valid))
 result=summary(tests);result.update(safe=s['simulation']is not False,objective=result['full']['objective'])
 save(d/'development.json',result);return result

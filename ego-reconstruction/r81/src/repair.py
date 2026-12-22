"""Closed development loop. A model proposes bounded actions. Tests and selection are deterministic."""
from pathlib import Path as P
import json,os,hashlib,subprocess,sys,shutil,copy
import cv2,numpy as np
from scipy.ndimage import distance_transform_edt
from stereo81 import image,load
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text('utf8'))
def save(p,x):P(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),'utf8')
def path(v):return P('results')/v
def freeze(v):
 d=path(v);b=read(d/'binding.json')
 for n,src in [('registration','registration.json'),('world','world.json'),('recipe','recipes/'+v+'.json')]:
  dst=d/(n+'.json')
  if not dst.exists():shutil.copyfile(src,dst)
  if sha(dst)!=b[n]:raise ValueError(n+' revision drift')
 for n,f in [('mesh','scene.blend'),('glb','scene.glb')]:
  if sha(d/f)!=b[n]:raise ValueError('mesh drift')
 for a in read(d/'registration.json')['atlases'].values():
  if sha(a['file'])!=a['sha256']:raise ValueError('atlas drift')
 return b
def stats(v):
 d=path(v);w=read(d/'world.json');cfg=read(d/'recipe.json');q=load(w['case'])
 A=[];ratios=[];samples=[]
 for i in cfg['views']:
  target=cv2.resize(image(w['case'],q,i),(960,728),interpolation=cv2.INTER_AREA)
  fn=d/f'left_{i}.png';im=cv2.imread(str(fn))
  delta=cv2.absdiff(im,target);err=float(delta.mean())
  gray=lambda a:cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(float)
  a,b=gray(im),gray(target);valid=(a>12)&(b>15)&(a<240)&(b<240)
  ratios.append(float(np.median((b[valid]+1)/(a[valid]+1))))
  cv2.imwrite(str(d/f'delta_{i}.jpg'),np.clip(delta.astype(float)*3,0,255).astype('uint8'))
  A.append(dict(frame=i,mae=err,sha=sha(fn),ratio=ratios[-1]))
  for mask in P('evidence/instances').glob(f'{i}_*.png'):
   region=cv2.imread(str(mask),0)>0
   if region.any():samples.append(dict(frame=i,id=mask.stem.split('_',1)[1],pixels=int(region.sum()),rgb_mae=float(delta[region].mean())))
 return dict(version=v,frames=A,mae=float(np.mean([r['mae']for r in A])),ratio=float(np.median(ratios)),segments=samples,segment_mae=float(np.mean([r['rgb_mae']for r in samples])) if samples else None)
def resume(v):
 d=path(v);freeze(v)
 for n in ['world','registration']:shutil.copyfile(d/(n+'.json'),n+'.json')
def repair_atlas(a,action,dst):
 # Preserve sample counts. A replacement is never counted as a new observation.
 t=cv2.imread(a['file']);h,w=t.shape[:2];src=t.copy()
 y,x=np.indices((h,w));bad=np.zeros((h,w),bool)
 if action=='continue-seam':
  c=np.load('evidence/print_support.npz')['counts']
  seam=(x-(.357*w+.31*y))
  bad=(c==0)|((y>.14*h)&(abs(seam)<.13*w)&(y<.45*h))
  # Sample parallel to the boundary first, then fill the unsighted sliver.
  for shift in [-.24,.24,-.11,.11,-.33,.38,-.51]:
   ox=(x+.31*shift*h).round().astype(int);oy=(y+shift*h).round().astype(int)
   keep=(ox>=0)&(ox<w)&(oy>=0)&(oy<h)&bad
   ox=ox.clip(0,w-1);oy=oy.clip(0,h-1)
   keep&=~bad[oy,ox]&(c[oy,ox]>0)
   t[keep]=src[oy[keep],ox[keep]];bad[keep]=False
  # Feather inferred seams while retaining the print in observed texels.
  ind=distance_transform_edt(bad,return_distances=False,return_indices=True)
  t=t[tuple(ind)];t[c==0]=cv2.GaussianBlur(t,(0,0),5)[c==0]
 elif action=='repeat-grout':
  # 150 mm tile pitch. Each row alternates four patterns.
  good=np.zeros((h,w),bool)
  rows=[];pitch=round(w*.15/1.6)
  for iy in range(4):
   y0=round(h*.148)+pitch*iy;x0=round(w*.048)
   for ix in range(10):
    u=x0+ix*pitch
    if u+pitch>w:continue
    rows.append((ix,iy,u,y0))
  # Tiles from the unobstructed left strip are the exemplar set.
  for ix,iy,u,b in rows:
   if .25*w<u<.69*w or u>.76*w or b<.2*h:
    opts=[(vx,vy)for x0,y0,vx,vy in rows if (x0-ix)%4==0 and (y0-iy)%2==0]
    if not opts:continue
    tx,ty=min(opts,key=lambda v:abs(v[0]-.22*w)+abs(v[1]-.5*h)*.18)
    if b+pitch<=h and ty+pitch<=h:
     t[b:b+pitch,u:u+pitch]=src[ty:ty+pitch,tx:tx+pitch];good[b:b+pitch,u:u+pitch]=True
  # Reject atlas ghosts of taps and soap bottles.
  roi=(x>.31*w)&(x<.87*w)&(y>.19*h)&(y<.88*h)
  for ox in [round(.6*w/1.6),-round(.6*w/1.6)]:
   hit=roi&(x-ox>=0)&(x-ox<w)&(x-ox<.30*w)
   t[hit]=np.roll(src,ox,axis=1)[hit]
 elif action=='stone-cleanup':
  sel=(x>.77*w)&(y<.50*h)
  tile=src[round(.62*h):round(.79*h),round(.86*w):round(.93*w)]
  t[sel]=tile[y[sel]%len(tile),x[sel]%tile.shape[1]]
  t=cv2.GaussianBlur(t,(3,3),0)
 else:raise ValueError(action)
 cv2.imwrite(str(dst),t)
 diff=np.any(t!=src,axis=-1)
 cv2.imwrite(str(dst.with_suffix('.edited.png')),diff.astype('uint8')*255)
 a.update(file=dst.as_posix(),sha256=sha(dst),reconstructed_pixels=int(diff.sum()),edited_mask=dst.with_suffix('.edited.png').as_posix())
def render(v,action='build'):
 exe=os.environ.get('BLENDER','/opt/blender/blender')
 with open('logs/'+v+'_'+action,'w')as f:
  subprocess.run([exe,'-b','--factory-startup','-t','12','--python-exit-code','14','-P',str(P(__file__).with_name('studio.py')),'--',v,action],stdout=f,stderr=subprocess.STDOUT,check=True)
def propose(old,v,patch):
 if not __debug__ or P('selection.json').exists():raise RuntimeError('Refuse edits to sealed run or disabled assertions')
 before=freeze(old);d=path(old);assert not path(v).exists()
 assert patch['parent']==before['mesh'] and patch['evidence']
 assert set(patch)<=set('evidence colors roughness struct lamps surface parent'.split())
 w=read(d/'world.json');q=read(d/'registration.json');cfg=read(d/'recipe.json')
 a=stats(old);g=2.2*np.log2(a['ratio'])
 cfg['exposure']+=float(np.clip(.68*g,-1.32,.55))
 for f in ['colors','roughness']:cfg[f].update(patch.get(f,{}))
 assert all(.01<=n<=1 for n in cfg['roughness'].values())
 for l in cfg['lamps']:l[2]*=np.clip(patch.get('lamps',1),.45,1.45)
 for z in patch.get('struct',[]):
  item,=[p for p in w['parts'] if p['id']==z['target']]
  assert item['kind']=='box' and item['position']==z['from'] and item['body']==None
  assert all(p['id']!=item['id']for p in w['contacts'])
  assert np.max(np.abs(np.subtract(z['position'],item['position'])))<=.15
  assert all(0<t<=2 for t in z['size'])
  item.update(position=z['position'],size=z['size'])
 action=patch.get('surface')
 if action:
  k={'repeat-grout':'tile','continue-seam':'print'}[action]
  repair_atlas(q['atlases'][k],action,P('textures',v+'_'+k+'.png'))
  if k=='tile':repair_atlas(q['atlases']['granite'],'stone-cleanup',P('textures',v+'_stone.png'))
 save('registration.json',q);w['registration']=sha('registration.json');w['revision']=v;save('world.json',w)
 save('recipes/'+v+'.json',cfg);save('recipes/'+v+'_decision.json',patch)
 assert w['contacts']==read(d/'world.json')['contacts'] and w['bodies']==read(d/'world.json')['bodies']
 try:
  render(v);freeze(v);b=stats(v)
  assert [i['frame']for i in a['frames']]==[i['frame']for i in b['frames']]
  passed=b['mae']<a['mae'] and (a['segment_mae'] is None or b['segment_mae']<=a['segment_mae'])
  info=dict(old=a,new=b,accepted=passed,active=v if passed else old,source=patch['evidence'],selection='strict development MAE improvement and no average instance deterioration. No production admission.')
  save(path(v)/'decision.json',info)
  if not passed:resume(old)
  print(v,'accepted',passed,[(r['mae'],r['segment_mae'])for r in [a,b]])
  return info['active']
 except Exception:
  resume(old);raise
if __name__=='__main__':
 old,v,packet=sys.argv[1:]
 proposal=read(packet)
 if 'parent' not in proposal:raise ValueError('must bind the parent scene')
 active=propose(old,v,proposal);P('active.txt').write_text(active)

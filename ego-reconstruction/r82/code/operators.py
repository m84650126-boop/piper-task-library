"""Transferable proposals. No per-recording parameters. Only registered training evidence is queried."""
from common82 import *
from fuse82 import project,complete,uvpoints
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
cv2.setNumThreads(3)
def visible(i,root):
 a=cv2.imread(str(root/'base'/f'left_{i}_id.png'),-1)
 return np.rint(a[:,:,2].astype(float)/256).astype(int),a[:,:,1].astype('f')*(5./65535)
def support_mask(world,points):
 occupied=np.zeros(points.shape[:2],bool)
 for name,b in world['bodies'].items():
  boxes=[s for s in world['contacts']if s['body']==name];bound=np.zeros(3)
  for s in boxes:
   half=np.array(s['size'])/2 if s['kind']=='box'else np.array([s['size'][0],s['size'][0],s['size'][1]/2])
   basis=abs(Rotation.from_euler('ZY',[s['angle'],s['pitch']]).as_matrix())
   bound=np.maximum(bound,abs(np.array(s['position']))+basis@half)
  local=(points-b['position'])@Rotation.from_euler('z',b['angle']).as_matrix()
  occupied|=np.all(abs(local)<bound+.005,axis=-1)
 return occupied
def store_texture(out,n,rgb,mad,base,fill,strength):
 gray=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY).astype('f')
 detail=gray-cv2.GaussianBlur(gray,(0,0),1.8)
 rough=np.clip(base+.002*np.abs(detail)-.004*np.clip(mad,0,38),.07,.96)
 maps={'rgb':rgb,'rough':rough*255,'height':np.clip(128+detail*2.3,0,255)}
 d=dict(fill=float(fill),strength=strength)
 for m,tex in maps.items():
  fn=f'{n}_{m}.png';need(cv2.imwrite(str(out/fn),np.uint8(tex)),'save texture');d[m]=fn
 return d
def surface(root,out,w,reg,policy):
 result={};report={};cfg=read(root/'seed/recipe.json')
 for j,(mat,a) in enumerate(reg['atlases'].items()):
  z=np.load(root/'cache'/(mat+'.npz'));c=z['counts'];rgb=z['raw'].copy()
  exclusion=support_mask(w,uvpoints(a,*c.shape))
  ok=(c>=2)&~exclusion
  # Remove isolated stereo outliers without inventing evidence in blind spots.
  ok&=cv2.boxFilter(ok.astype('f'),-1,(7,7))>.19
  if policy['robust']:ok&=(z['mad']<24)&((z['strict']>0)|(c>=5))
  prev=np.load(root/'seed'/(mat+'.npz'))['counts']>0
  if ok.mean()<.01:continue
  m=~ok
  rgb=complete(m,rgb,policy['fill_method'])
  # Mid-frequency reflectance estimate. Avoid single image relighting based on ground truth.
  med=cv2.medianBlur(rgb,3)
  rgb=cv2.addWeighted(rgb,.64,med,.36,0)
  rgb=np.clip(rgb.astype('f')*policy['gain'],0,255).astype('uint8')
  prior_count=0
  if int(policy['tag'][1:])>=3 and policy['issues']['occlusion']:
   # Retain unobstructed, locally consistent prior detail only as inferred texture.
   prior=cv2.imread(str(root/'seed'/a['file']));delta=cv2.absdiff(prior,rgb).astype('f').mean(2)
   support=np.load(root/'seed'/(mat+'.npz'))['counts']
   likelihood=np.clip((48-delta)/32,0,1)*(support>=2)*(~exclusion)
   weight=cv2.GaussianBlur(likelihood.astype('f'),(0,0),2.3)*m*.68
   rgb=np.clip((1-weight[...,None])*rgb+weight[...,None]*prior,0,255).astype('uint8')
   prior_count=int((weight>.1).sum());cv2.imwrite(str(out/f'map{j}_prior.png'),np.uint8(weight*255))
  id='map'+str(j)
  maps=store_texture(out,id,rgb,z['mad'],cfg['roughness'].get(mat,.5),cfg['fill'].get(mat,0),policy['micro'])
  result[mat]=maps
  report[mat]=dict(pixels=c.size,old_direct=float(prev.mean()),supported=float(ok.mean()),new_direct=float((ok&~prev).mean()),lost=float((prev&~ok).mean()),masked=float(exclusion.mean()),inferred=float(m.mean()),previously_unseen_supported=int((ok&~prev).sum()))
  report[mat]['prior_blended_inferred']=prior_count
  color=np.zeros((*c.shape,3),'uint8');color[:]=[84,76,70];color[ok&prev]=[126,159,48];color[ok&~prev]=[15,175,240]
  cv2.imwrite(str(out/(id+'_support.png')),color)
  np.savez_compressed(out/(id+'_evidence.npz'),support=ok,timestamp_index=np.where(ok,z['source'],-1),counts=c)
 save(out/'coverage.json',report);return result
def material(root,q,reg,policy):
 catalog=read(root/'base/catalog.json');obs={};markers=[]
 for i in q['dev']:
  ids,z=visible(i,root)
  raw=cv2.resize(cv2.imread(str(root/'dev'/f'left_{i}.png')),ids.shape[::-1],interpolation=3)
  syn=cv2.imread(str(root/'base'/f'left_{i}.png'))
  xyz=np.load(root/'dev'/f'{i}.npz')['xyz']
  cam=q['cameras'][f'left_{i}'];T=np.array(cam['T']);dist=(xyz-T[:3,3])@T[:3,2]
  gate=abs(dist-z)<np.clip(.023+.025*z,.02,.065)
  for k,v in catalog.items():
   m=v['material']
   if m in reg['atlases']:continue
   region=(ids==int(k));roi=(cv2.erode(region.astype('uint8'),np.ones((3,3),'uint8'))!=0)&gate
   if v['body']:
    proof=root/'seed/masks'/str(i)/(str(i)+'_'+v['body']+'.png')
    if not proof.exists():continue
    roi&=cv2.imread(str(proof),0)>0
   if roi.sum()<24:continue
   a,b=[im[roi,::-1].astype(float) for im in [raw,syn]]
   e=np.median(np.abs(a-b),axis=1);inlier=e<np.minimum(75,np.median(e)+24)
   if inlier.sum()<16:continue
   log=np.log((a[inlier]+12)/(b[inlier]+12))
   contrast=float(np.std(a[inlier].mean(1))-np.std(b[inlier].mean(1)))
   residual=[]
   if int(policy['tag'][1:])>=3:
    for im in [raw,syn]:
     g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('f')
     residual.append(float(np.median(abs(g-cv2.GaussianBlur(g,(0,0),1.35))[roi])))
   obs.setdefault(m,[]).append((np.median(log,axis=0),contrast,int(inlier.sum()),v,residual))
 mats={}
 for m,items in obs.items():
  v=items[0][3];rr=np.median([a[0]for a in items],axis=0)
  fac=np.exp(policy['response']*np.clip(rr,-.36,.36)*2.2)
  base=np.clip(np.array(v['base'])*fac,.0005,.97)
  rough=np.clip(v['rough']-np.median([a[1]for a in items])*.0025,.07,.94)
  mats[m]=dict(base=base,rough=float(rough),samples=sum(i[2]for i in items),observations=len(items))
  if items[0][4]:
   signal,existing=np.median([o[4]for o in items],axis=0)
   mats[m]['detail']=float(np.clip((signal-existing)/10,0,.32))
 return mats
def match(part,cat):
 return next((v for v in cat.values() if not v['body']and v['material']==part['material']and np.linalg.norm(np.subtract(v['origin'],part['position']))<1e-4),None)
def swept_clear(w,axis,old,new,vec,size):
 # Minimal separation against every rotated rigid collision proxy including compound bodies.
 for c in w['contacts']:
  if c['body'] is None:continue
  body=w['bodies'][c['body']];r=Rotation.from_euler('z',body['angle']).as_matrix()
  center=np.array(body['position'])+r@c['position']
  half=np.array(c['size'])/2 if c['kind']=='box'else np.array([c['size'][0],c['size'][0],c['size'][1]/2])
  radius=abs(r@Rotation.from_euler('ZY',[c['angle'],c['pitch']]).as_matrix())@half
  if any(abs(center[k]-vec[k])>radius[k]+size[k]*.5+.005 for k in range(3) if k!=axis):continue
  if min(old,new)-radius[axis]-.005<=center[axis]<=max(old,new)+radius[axis]+.005:return False
 return True
def structure(root,q,w,reg,policy):
 # Fit box boundaries from training-only stereo point support along the slab normal.
 # Motion, isolated depth spikes and contacts near an interactive body forbid updates.
 cloud=np.load(root/'cache/cloud.npy');X=cloud[:,:3];cat=read(root/'base/catalog.json')
 adjust=[];notes=[];extras=[]
 for j,p in enumerate(w['parts']):
  if p['kind']!='box'or p['body']or p.get('angle',0)or p['material']in reg['atlases']:continue
  size=np.array(p['size']);a=int(size.argmin());vec=np.array(p['position'],float);axes=[i for i in range(3)if i!=a]
  if size[axes].min()<.17 or size.max()<.50 or a==2:continue
  obj=match(p,cat)
  if not obj:continue
  center=np.median([np.array(q['cameras'][f'left_{i}']['T'])[a,3]for i in q['train']]);sign=np.sign(center-vec[a])
  face=vec[a]+size[a]*sign*.5
  inside=(abs(X[:,axes]-vec[axes])<size[axes]*.485).all(axis=1)
  sel=inside&(abs(X[:,a]-face)<.048);pts=cloud[sel]
  if len(pts)<120:continue
  hist,edges=np.histogram(pts[:,a]-face,bins=48,range=(-.048,.048));off=edges[gaussian_filter1d(hist.astype(float),2).argmax()]+.001
  agree=pts[abs(pts[:,a]-face-off)<.010]
  if len(agree)<80:continue
  span=np.ptp(np.percentile(agree[:,axes],[4,96],axis=0),axis=0)
  proof=dict(part_index=j,offset=off,samples=len(agree),times=len(set(agree[:,6])),span=span)
  notes.append(proof)
  if not (span.min()>.09 and proof['times']>=3 and .004<abs(off)<.038):continue
  collision=[s for s in w['contacts']if s['body']==None and s['position']==p['position']and s['size']==p['size']]
  if not collision:continue
  # Reject a new surface if a moving object's centre lies close to its cropped support.
  if int(policy['tag'][1:])>=3:
   if not swept_clear(w,a,face,face+off*policy['geometry'],vec,size):continue
  elif any(abs(b['position'][a]-face)<.18 and np.all(abs(np.array(b['position'])[axes]-vec[axes])<size[axes]*.5+.10)for b in w['bodies'].values()):continue
  new=vec.copy();new[a]+=off*policy['geometry']
  p['position']=new.tolist()
  for s in collision:s['position']=p['position']
  adjust.append(dict(name=obj['name'],position=new,size=size))
 save(root/policy['tag']/'structure.json',notes)
 return adjust,extras
def apply(root,policy):
 out=root/policy['tag'];out.mkdir(exist_ok=False)
 q=read(root/'split.json');reg=read(root/'seed/registration.json');w=read(root/'seed/world.json')
 t=surface(root,out,w,reg,policy);m=material(root,q,reg,policy)
 a,b=structure(root,q,w,reg,policy);faces=[]
 if policy.get('detail'):
  from detail import detail
  faces,new=detail(root,out,q,w,reg,policy);b.extend(new)
 if int(policy['tag'][1:])>=3 and policy['issues']['structure']:
  from edges import boundaries
  a.extend(boundaries(root,out,q,w,reg,policy['geometry'],a))
 edits=dict(textures=t,materials=m,boxes=b,adjust=a,faces=faces)
 save(out/'edits.json',edits)
 w['revision']=policy['tag'];w['appearance_binding']=sha(out/'edits.json');w['seed']=q['seed']['world']
 save(out/'world.json',w)
 print(root,'materials',len(m),'offsets',len(a),'new',len(b),'facets',len(faces),flush=True)
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(lambda r:apply(r,read(sys.argv[1])),case_dirs()))

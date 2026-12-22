"""Transfer color to oriented faces and detect depth-supported continuous edge bands.
All proposals are constructed in metric box coordinates. No named object special cases.
"""
from common82 import *
from operators import match,store_texture
from fuse82 import project,reduce,complete
import numpy as np,cv2
from scipy.spatial.transform import Rotation
from scipy.signal import find_peaks
def descriptors(root,q):
 for i in q['train']:
  c=q['cameras'][f'left_{i}'];T=np.array(c['T'])
  im=cv2.resize(cv2.imread(str(root/'dev'/f'left_{i}.png')),(q['wh'][0]//2,q['wh'][1]//2),interpolation=3)
  yield im,np.load(root/'dev'/f'{i}.npz')['xyz'],c,T[:3,3]
def planes(w,reg,catalog):
 for j,p in enumerate(w['parts']):
  if p['body'] or p['kind']!='box'or p['material']in reg['atlases']:continue
  size=np.asarray(p['size']);obj=match(p,catalog)
  if not obj or sorted(size)[1]<.115:continue
  R=Rotation.from_euler('z',p.get('angle',0)).as_matrix()
  for a in range(3):
   b,c=[i for i in range(3) if i!=a]
   if min(size[b],size[c])<.105:continue
   if size[b]*size[c]>2.5:continue
   for sign in [-1,1]:
    norm=R[:,a]*sign;origin=np.array(p['position'])+norm*size[a]/2
    yield j,obj,p,size,R,a,b,c,sign,norm,origin
def band(img,seen,span):
 # Estimate horizontal cross sections only on bands with broad coverage.
 if min(img.shape[:2])<20:return []
 gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(float)
 delta=np.abs(gray[4:]-gray[:-4]);mask=seen[4:]&seen[:-4]
 valid=mask.sum(1);scores=((delta>16)&mask).sum(1)/np.maximum(valid,1)
 scores[valid<max(30,span*.10)]=0
 ids=find_peaks(scores,height=.52,distance=max(5,int(span*.015)))[0]
 return sorted([(i+2,float(scores[i]),np.where(mask[i]&(delta[i]>16))[0])for i in ids],key=lambda t:-t[1])[:2]
def detail(root,out,q,w,reg,policy):
 cat=read(root/'base/catalog.json');frames=list(descriptors(root,q));faces=[];boxes=[];audit=[]
 candidates=list(planes(w,reg,cat))
 for j,obj,p,size,R,a,b,c,sign,norm,origin in candidates:
  valid=[]
  for im,grid,cam,eye in frames:
   if (eye-origin)@norm<.035:continue
   pts=np.asarray([origin+u*R[:,b]*size[b]+v*R[:,c]*size[c]for u in [-.49,0,.49]for v in [-.49,0,.49]])
   uv,z=project(pts,cam)
   if ((z>.03)&(uv[:,0]>0)&(uv[:,0]<im.shape[1]*2)&(uv[:,1]>0)&(uv[:,1]<im.shape[0]*2)).any():valid.append((im,grid,cam,eye))
  if len(valid)<2:continue
  k=min(720/max(size[b],size[c]),740)
  h,wd=[int(round(size[i]*k))for i in [c,b]]
  x=((np.arange(wd)+.5)/wd-.5)*size[b];y=(.5-(np.arange(h)+.5)/h)*size[c]
  points=(origin+x[None,:,None]*R[:,b]+y[:,None,None]*R[:,c]).astype('f')
  evidence=[]
  for im,grid,cam,eye in valid:
   uv,z=project(points,cam);uv=(uv*.5).astype('f');observed=cv2.remap(grid,uv,None,cv2.INTER_NEAREST)
   d=observed-points;normal_d=d@norm
   keep=(z>.04)&(np.linalg.norm(d,axis=-1)<.074)&(abs(normal_d)<.046)&np.any(observed!=0,axis=-1)
   if keep.sum()<80:continue
   color=cv2.remap(im,uv,None,cv2.INTER_LINEAR)
   evidence.append((color,keep&(abs(normal_d)<.026),keep))
  if len(evidence)<2:continue
  r=reduce(evidence);seen=(r['counts']>=2)&(r['mad']<24)
  seen&=cv2.boxFilter(seen.astype('f'),-1,(5,5))>.26
  if seen.sum()<300 or seen.mean()<.021:continue
  rgb=complete(~seen,r['raw'],'harmonic')
  extent=np.where(seen)
  spread=np.ptp(extent[1])/wd
  token='surface_'+str(len(faces));obs=dict(object_index=j,uv=[b,c],side=sign,samples=int(seen.sum()),fraction=float(seen.mean()),frames=len(evidence))
  audit.append(obs)
  # Do not project transient chroma into unsighted portions of large planes.
  prior=255*np.array(obj['base'])**(1/2.2)
  from scipy.ndimage import distance_transform_edt
  fades=np.clip(distance_transform_edt(~seen)/max(8.,.10*k),0.,1.)[:,:,None]
  weight=np.clip(.85-.65*fades,.18,.9)
  tex=np.clip(rgb*policy['gain']*weight+prior*(1-weight),0,255).astype('uint8')
  f=store_texture(out,token,tex,r['mad'],obj['rough'],.18,policy['micro'])
  faces.append(dict(**f,name=obj['name'],axes=[b,c],axis=a,sign=sign))
  np.savez_compressed(out/(token+'_provenance.npz'),supported=seen,count=r['counts'])
  if c!=2 or a==2 or abs(p.get('angle',0))>.01 or spread*size[b]<.18:continue
  if any(abs((np.array(v['position'])-origin)@norm)<.16 for v in w['bodies'].values()):continue
  for row,confidence,columns in band(rgb,seen,wd):
   l,u=[int(t) for t in np.percentile(columns,[1,99])]
   if x[u]-x[l]<.155 or (u-l)/wd<.13:continue
   pt=origin+norm*.002+R[:,c]*y[row]+R[:,b]*(x[l]+x[u])*.5
   dims=np.zeros(3);dims[a]=.004;dims[b]=x[u]-x[l];dims[c]=.009
   label='edge_'+str(len(boxes))
   color=np.median(rgb[row-1:row+2,l:u],axis=(0,1))[::-1]
   block=dict(id=label,size=dims.tolist(),position=pt.tolist(),base=np.clip((color/255)**2.2,.002,.95).tolist(),confidence=confidence)
   boxes.append(block)
   obs.setdefault('edge_bands',[]).append(label)
 for z in boxes:
  item=dict(id=z['id'],size=z['size'],position=z['position'],body=None,angle=0.,kind='box')
  w['parts'].append(dict(**item,material=z['id'],bevel=.0008));w['contacts'].append(dict(**item,pitch=0.))
 save(out/'facets.json',audit)
 return faces,boxes

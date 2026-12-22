"""Precompute appearance supports from registered training pixels only."""
from common import *
from bounds import support_mask
import cv2,numpy as np,warnings
cv2.setNumThreads(2)
def avg(x,k):return cv2.boxFilter(x,-1,(k,k))
def fit(root):
 q=read(root/'split.json');al=read(root/'alignment.json');d=root/'cache';d.mkdir(exist_ok=True)
 W,H=q['wh'];ims=[];depth=[];K=[];T=np.array(al['cameras'],'f');K0=[]
 for j,i in enumerate(q['train']):
  im=cv2.imread(str(root/'dev'/f'left_{i}.png'));ims.append(im)
  c=q['cameras']['left_'+str(i)];K.append(np.array(c['K'],'f'));raw=np.array(c['T'],'f')
  v=np.load(root/'dev'/f'{i}.npz')['xyz'];M=T[j]@np.linalg.inv(raw)
  depth.append(np.where((v!=0).any(2,keepdims=True),v@M[:3,:3].T+M[:3,3],0).astype('f'))
 for ix,(name,desc)in enumerate(read(root/'surfaces.json').items()):
  tag='map'+str(ix);bgr=cv2.imread(str(root/'anchor'/(tag+'_rgb.png')));h,w=bgr.shape[:2]
  a=dict(desc,depth=al['planes'][ix]);p=grid(a,h,w);exclude=support_mask(read(root/'anchor/world.json'),p)
  z=layout(a)[-1];obs=[];valid=[];rank=[];cosines=[];strong=[]
  for j,(im,t,k,cloud)in enumerate(zip(ims,T,K,depth)):
   u,dist=project(p,t,k);ok=(dist>.09)&(u[:,:,0]>5)&(u[:,:,0]<W-5)&(u[:,:,1]>5)&(u[:,:,1]<H-5)&~exclude
   hit=cv2.remap(cloud,u*.5,None,cv2.INTER_NEAREST);err=np.linalg.norm(hit-p,axis=2)
   eps=np.clip(.006+.013*dist**2,.006,.026);good=ok&(err<eps)
   # Permit unsupported low-texture interiors only when surrounded by depth agreement.
   area=avg(good.astype('f'),13);conflict=(hit!=0).any(2)&(err>eps*1.7)
   track=ok&~conflict&((good&(area>.07))|(area>.39))
   c=cv2.remap(im,u,None,cv2.INTER_LINEAR)
   g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY).astype('f')
   sharp=avg(abs(g-cv2.GaussianBlur(g,(0,0),1.25)),17)
   cos=np.minimum(1,abs(t[z,3]-a['depth'])/np.maximum(.01,np.linalg.norm(p-t[:3,3],axis=2)))
   scale=np.clip((k[0,0]/np.maximum(dist,.09))*np.sqrt(cos)/1600,.1,2)
   quality=(.25+scale)*(.38+cos)*(.5+np.minimum(1.5,sharp/6))*(.2+.8*area)
   obs.append(c);valid.append(track);rank.append(quality);strong.append(good);cosines.append(cos)
  colors=np.stack(obs);valid=np.stack(valid);strong=np.stack(strong);rank=np.stack(rank)
  with warnings.catch_warnings():
   warnings.simplefilter('ignore');med=np.nan_to_num(np.nanmedian(np.where(valid[:,:,:,None],colors.astype('f'),np.nan),axis=0))
  delta=abs(colors.astype('f')-med).mean(3);consistent=valid&(delta<30)
  votes=consistent.sum(0);observed=(votes>=2)&((consistent&strong).sum(0)>=1)&~exclude
  observed&=avg(observed.astype('f'),5)>.22
  # Patch selection is common to every input. Preserve one source across each region.
  costs=[];gains=[]
  for j in range(len(ims)):
   ok=consistent[j]&observed
   gains.append(float(np.clip(np.median((med[ok].mean(1)+18)/(colors[j][ok].mean(1)+18)),.85,1.16))if ok.sum()>128 else 1.)
   quality=rank[j]*np.exp(-delta[j]/28)*consistent[j]
   costs.append((.15*quality+.85*avg(quality,27))*consistent[j])
  costs=np.array(costs);best=costs.argmax(0)
  # Keep the full spatial frequencies of the primary observation. Sample at 2x UV density.
  big=grid(a,h*2,w*2);ref=cv2.resize(bgr,(w*2,h*2),interpolation=cv2.INTER_CUBIC)
  winner=cv2.resize(best.astype('uint16'),(w*2,h*2),interpolation=0)
  vis=cv2.resize(observed.astype('uint8'),(w*2,h*2),interpolation=0)>0
  for j,(im,t,k)in enumerate(zip(ims,T,K)):
   use=(winner==j)&vis
   if not use.any():continue
   sy,sx=np.nonzero(use)
   for start in range(0,len(sy),25000):
    sel=(sy[start:start+25000],sx[start:start+25000]);uv,_=project(big[sel],t,k)
    ref[sel]=np.clip(cv2.remap(im,uv[:,None,:],None,cv2.INTER_CUBIC)[:,0]*gains[j],0,255)
  # Fit log frame exposure, diffuse colour and a nonnegative angular specular term.
  # Co-located broad light proxy, no calibrated radiometry. Pick roughness on data with angle diversity.
  L=np.stack([colors[j].astype('f').mean(2)*gains[j]for j in range(len(ims))]);cs=np.stack(cosines)
  wts=consistent.astype('f');n=np.maximum(1,votes).astype('f')
  y=(L*wts).sum(0)/n;Y=L-y;var=(wts*Y**2).sum(0)/n
  rough=np.full((h,w),.53,'f');amp=np.zeros((h,w),'f');besterr=var.copy()
  wide=((cs*wts).max(0)-np.where(consistent,cs,1.).min(0)>.075)&(votes>=4)&observed
  for rho in [.23,.4,.58,.78]:
   f=cs**(2/rho**2);mu=(f*wts).sum(0)/n;f-=mu
   spec=np.clip((wts*Y*f).sum(0)/((wts*f*f).sum(0)+.08),0,46)
   loss=(wts*(Y-f*spec)**2).sum(0)/n+.003*spec**2
   improve=wide&(loss<besterr-.4)
   rough[improve]=rho;amp[improve]=(spec*mu)[improve];besterr[improve]=loss[improve]
  np.savez(d/(tag+'.npz'),support=observed,excluded=exclude,gain=gains,winner=np.where(observed,best,-1).astype('int16'),votes=votes.astype('uint8'),rough=rough,specular=amp,wide=wide,median=med.astype('uint8'),valid=consistent&observed[None],quality=costs.astype('float16'))
  cv2.imwrite(str(d/(tag+'.png')),ref)
  print(root,tag,ref.shape,'support',round(observed.mean(),3),'fit',round(wide.mean(),3),'nonconstant',round((amp>0).mean(),3),flush=True)
 save(d/'done.json',dict(alignment=sha(root/'alignment.json'),time=now()))
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(2)as pool:list(pool.map(fit,scenes()))

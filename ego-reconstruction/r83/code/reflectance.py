"""Partial, regularized inverse appearance from calibrated multi-view evidence."""
from common import *
import cv2,numpy as np
cv2.setNumThreads(3)
def colour_maps(root,out,policy):
 cache=root/'cache';rows=[];materials={}
 for i,(name,surf) in enumerate(read(root/'surfaces.json').items()):
  tag='map'+str(i);z=np.load(cache/(tag+'.npz'));im=cv2.imread(str(cache/(tag+'.png'))).astype('f')
  h,w=im.shape[:2];up=lambda x:cv2.resize(np.asarray(x,'f'),(w,h),interpolation=cv2.INTER_LINEAR)
  supported=z['support'];med=up(z['median']);wide=z['wide'];spec=up(z['specular'])
  # Soft boundary feather within supported areas. Outside, retain the locked prior as inferred.
  conf=up(np.clip(cv2.distanceTransform(supported.astype('uint8'),1,3)/3,0,1))
  prior=cv2.resize(cv2.imread(str(root/'anchor'/(tag+'_rgb.png'))),(w,h),interpolation=cv2.INTER_CUBIC).astype('f')
  Y=im.mean(2);s=policy['inverse']
  # Separate slowly varying illumination and the fitted angular lobe in log space.
  low=cv2.resize(cv2.GaussianBlur(cv2.resize(np.log(np.maximum(8,Y-spec)),(max(3,w//24),max(3,h//24)),interpolation=3),(0,0),5),(w,h))
  reference=np.median(low[conf>0])if conf.max()>0 else 4.
  illumination=np.clip(low-reference,-.25,.25)
  alb=(im-s*spec[...,None])*np.exp(-s*illumination[:,:,None])
  # Reduce chromatic outliers without blurring edges or mixing hypotheses at all pixels.
  diff=abs(im-med).mean(2);outlier=np.clip((diff-25)/50,0,.8)*policy['ghost']
  alb+=outlier[:,:,None]*(med-alb)
  # Attenuate high-frequency gain on weak evidence; no synthesized support labels.
  detail=alb-cv2.GaussianBlur(alb,(0,0),1.65)
  alb+=policy['clarity']*np.clip(detail,-16,16)
  alb=conf[:,:,None]*alb+(1-conf[:,:,None])*prior
  rough=up(cv2.bilateralFilter(z['rough'],7,.16,4))
  rough=(.6*rough+.4*.54)*conf+.54*(1-conf)
  height=128+np.clip(detail.mean(2)*.55,-16,16)*conf
  target=dict(fill=policy['fill'],strength=.08)
  for key,x in [('rgb',alb),('height',height),('rough',rough*255),('support',supported*255),('irradiance',128+illumination*270),('specular',spec*5)]:
   fn=tag+'_'+key+'.png';need(cv2.imwrite(str(out/fn),np.clip(x,0,255).astype('uint8')),'write material')
   if key in ['rgb','rough','height']:target[key]=fn
  materials[name]=target
  rows.append(dict(index=i,pixels=[w,h],support=float(supported.mean()),view_diversity=float(wide.mean()),fitted_highlight_fraction=float((z['specular']>0).mean()),median_views=float(np.median(z['votes'][supported])),prior_only=float(1-supported.mean())))
  np.savez_compressed(out/(tag+'_source.npz'),winner=z['winner'],count=z['votes'],support=supported)
 save(out/'material.json',materials);save(out/'evidence.json',rows)
 w=read(root/'anchor/world.json');w['revision']='R8.3 '+out.name
 w['appearance_binding']=dict(material=sha(out/'material.json'),splat=sha(out/'gaussians.npz'))
 save(out/'world.json',w)

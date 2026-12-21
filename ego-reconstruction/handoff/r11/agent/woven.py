from constraints import *
from pathlib import Path
from functools import lru_cache
from scipy.interpolate import PchipInterpolator
import design as de
@lru_cache(maxsize=4)
def source(i):return img(de.key,de.q,i)
def surf(tag,i,top,bot,depth,axis=1,scale=1.,thick=.006,rough=.7,fill=.61,curve=.009,fold=.004,cols=31,rows=15,metal=0):
 """Fit a rippled ruled surface with boundaries traced on actual object. UV only from its own training crop."""
 assert i in (0,de.N-1)
 code='100'if i==0 else '200';code=code[:2]+'L'
 u,v=np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows))
 def interp(a):return PchipInterpolator(np.linspace(0,1,len(a)),a)(u)
 T=interp(top);B=interp(bot);uv=T*(1-v[:,:,None])+B*v[:,:,None]
 if np.ndim(depth)==0:dep=depth+u*0
 else:dep=interp(depth[0])*(1-v)+interp(depth[1])*v
 dep=dep+(-1 if axis==1 else 1)*(curve*np.sin(np.pi*u)*np.sin(np.pi*v)+fold*np.cos(24*u+3*v)*np.cos(5*v))
 K,M,o=camera_key(code);ray=np.concatenate([uv*2,np.ones_like(v[:,:,None])],2)@np.linalg.inv(K).T@M.T
 V=o+ray*((dep-o[axis])/ray[:,:,axis])[:,:,None]
 face=[]
 for b in range(rows-1):
  for a in range(cols-1):
   j=b*cols+a;face.extend([[j,j+cols,j+1],[j+1,j+cols,j+cols+1]])
 hi=cv2.resize(np.float32(uv)*2,(max(80,int(np.ptp(uv[:,:,0])*2)),max(54,int(np.ptp(uv[:,:,1])*2))),interpolation=cv2.INTER_CUBIC)
 pic=cv2.remap(source(i),hi,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
 pic=pic.astype(float);pic+=.37*(pic-cv2.GaussianBlur(pic,(0,0),1.6))
 texture(tag,pic*scale)
 V=V.reshape(-1,3);cen=V.mean(0)
 add(tag,cen,[max(.01,np.ptp(V[:,0])),max(.01,np.ptp(V[:,2]))],'91939a',tag,rough,0,kind='sheet',V=V-cen,V2=V-cen,F=face,UV=np.c_[u.flatten(),1-v.flatten()],thick=thick,fill=fill,metal=metal)
 return V.reshape(rows,cols,3)
def trim(tag,points,r,c):
 cord(tag,points[::3],r,c,rough=.86)
def inventory():return {v['name']:v for v in de.plan['shapes']}
def fix_bed(n):
 o=inventory()
 # Recover the drape edges of four different pieces; retain volumes behind their unobserved surfaces.
 remove('DrapedHem','Tag','DarkRail')
 for j in range(4):
  t=o['Linen'+str(j)]
  t.update(xyz=[1.14,.527,.409+j*.067],size=[.487,.399,.082],R=R(.065),skin='',color=['40374c','44823b','96a6bb','655b41'][j],fill=.35)
 o['Bolster'].update(xyz=[1.102,.415,.766],size=[.78,.194,.18],R=R(.24)@R(-.096,'y'),bevel=.071)
 # Measured depths of the edges follow the yaw of the seat. Return edges, selvage and folded corners are separate.
 a=surf('Racer',367,[(520,220),(541,227),(565,233),(601,234),(627,235)],[(528,254),(542,261),(565,259),(595,259),(621,258)],[[.28,.21,.126],[.28,.21,.14]],thick=.018,fill=.69)
 trim('RedHem',a[-1],.0029,'b9aeb2')
 a=surf('Clover',367,[(540,231),(580,218),(604,204),(629,176)],[(543,234),(576,232),(603,233),(634,231)],[[.24,.22,.21,.254],[.227,.186,.14,.117]],thick=.011,curve=.021,fill=.69)
 trim('GreenSeam',a[-1],.0028,'4c972b')
 a=surf('FoldPale',367,[(517,183),(542,194),(566,200),(591,192),(612,169),(634,156)],[(538,228),(557,225),(582,217),(600,207),(621,182),(635,167)],[[.3,.259,.27,.27],[.227,.192,.202,.232]],fill=.64,thick=.016,curve=.014)
 trim('Piping',a[-1],.0026,'474961')
 a=surf('Fur',367,[(523,174),(557,164),(586,152),(616,139),(637,132)],[(554,196),(573,194),(590,187),(614,162),(636,144)],[[.30,.28,.309],[.245,.227,.239]],fill=.63,thick=.021,curve=.02,fold=.006)
 for i in range(0,30,2):
  x=a[-1,i]
  tube('Tuft'+str(i),x,x+np.array([.002*sin(i),-.006,-.008+.004*cos(i*4)]),.0029,'726749')
 # Front rail and back fabric side
 tube('DarkRail',[.89,.262,.335],[.89,.263,.675],.013,'39201c')
 o['Ochre']['xyz']=[1.127,.49,.823]
 o['ChairLeg1']['xyz']=[1.414,.307,.19];o['ChairLeg1']['size'][0]=.015
 o['ChairLeg0']['xyz']=[.91,.305,.19]
 o['Cup'].update(xyz=[1.952,.938,.186],color='85888a'); 
 for q in ['Lip','Inset','Opening']:o[q]['xyz']=np.array(o[q]['xyz'])+[-.068,.127,0]
 add('CottonTag',[.796,.259,.738],[.034,.006,.017],'c8c1b9',b=.002)
 # Oak grain is mapped parallel to boards; horizontal in atlas, stretched along world y.
 wood=noise('Wood','827c6c',[(34,2,3),(189,8,3.8),(439,9,2.8),(1050,14,1.6),(1500,60,2),(2012,1220,2)],2048,1200)
 for j in range(24):o['Join'+str(j)].update(color='615c50',size=[.0013,4,.0009])
 o['Oak'].update(fill=.48,rough=.56)
 o['StoolSeat'].update(color='929697',rough=.35)
 # Keep a broad web and a continuous toe ring around each molded opening.
 for j in range(4):
  o['StoolFoot'+str(j)].update(size=[.075,.102,.275],color='989da1')
  o['Arch'+str(j)].update(size=[.059,.180,.087],color='999e9f')
 # Cord tails and device tip derived from prior development rays, preserve black web clearance.
 import __main__ as ctx
 ctx.line_on_floor('Tail',[(891,739),(924,760),(965,748),(978,703),(946,643)],.0034,'e9e5d6')
 h=ctx.pb-ctx.pa;end=ctx.pa-.61*h
 ctx.slab('CableEnd',ctx.pa,end,.045,.025,'c1c4c8')
 ctx.slab('Jack',ctx.pa+[0,0,.014],end+[0,0,.014],.019,.002,'1c1e2a')
 ctx.line_on_floor('TailThin',[(972,666),(997,703),(1006,747),(952,764),(929,761)],.003,'e7e6dc')
 # Vary fleece microtexture without altering the mechanical grid.
 noise_map=cv2.imread(str(de.D/'textures/Fleece.png')).astype('f')
 rng=np.random.default_rng(2026)
 texture('Fleece',noise_map*[.99,1.01,1.01]+rng.normal(0,2.2,noise_map.shape[:2])[:,:,None])

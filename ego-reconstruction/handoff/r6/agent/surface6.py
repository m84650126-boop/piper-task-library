"""Supplementary material pass. Retain all previous files and the 11 rigid frames."""
from common import *
import shutil
base=D/'detail';d=D/'surface';d.mkdir(exist_ok=True);out=d/'textures'
shutil.copytree(base/'textures',out,dirs_exist_ok=True)
q=read(base/'spec.json');q['stage']='surface'
q['edit']['emission'].update(board=.73,red=.62,cap=.48,stone=.53)
q['colors']['cap']='d6d7df'
q['views'].update(read(F/'second/cameras.json'))
for o in q['room']:
 if o['name'].startswith('screw'):
  o['pos'][1:]=[-.032,.05215];o['size']=[.005,.005,.0003]
 if o['name']=='wood':o['rot'][1]=-.153
save(d/'spec.json',q)
h=q['height'];zz,rr=np.array(q['profile']).T
def remap(a,uv):return cv2.remap(a,uv.astype('f'),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def sharp(a,w=1):return a+w*(a-cv2.GaussianBlur(a,(0,0),1.5))
def write(k,b):cv2.imwrite(str(out/(k+'.png')),b.clip(0,255).astype('uint8'))
def old(k):return cv2.imread(str(base/'textures'/(k+'.png'))).astype('f')
def get(i):
 assert i in cal['train'];return image(i,'left').astype('f')
frames={i:get(i) for i in [0,104,110,714,1034,1043]}
sources={};summary={}
# Use one sharply aligned time for high contrast details, avoiding a median across barcode strokes.
w,t=512,328
theta,z=np.meshgrid(np.arange(w)*2*np.pi/w,np.linspace(h,0,t));r=np.interp(z,zz,rr)
p=np.stack([np.cos(theta)*r,np.sin(theta)*r,z],-1)
n=np.stack([np.cos(theta),np.sin(theta),-np.gradient(r,axis=0)/np.gradient(z,axis=0)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
def mount(j,k,phase,i):
 pose=q['poses'][phase][k];ROT=np.array(pose['R']);W=p@ROT.T+pose['xyz'];N=n@ROT.T
 V=local(camera(i)[2])-W;dot=(V*N).sum(2)/np.linalg.norm(V,axis=-1)
 uv=proj(matrix(i),W);a=remap(frames[i],uv);b,g,c=cv2.split(a)
 strong=(c>g*1.36)&(c>b*1.23)&(c>53)
 near=cv2.blur(strong.astype('f'),(61,67))
 # Light print and grey barcode strokes are on the sleeve even when saturation approaches zero.
 paper=((abs(g-b)<52)&(c>g*.71)&(c>b*.64)&(c>60)&(near>.029))
 skin=(g>b+11)&(c>g+2)&(c<1.42*g)&(c>b+22)
 ok=(z<.755*h)&(dot>.235)&(z>.002)&~skin&(strong|paper)
 ok&=(uv[:,:,0]>4)&(uv[:,:,0]<1916)&(uv[:,:,1]>4)&(uv[:,:,1]<1450)
 if phase=='end':
  # Dilated hand boundary on the two developmental-end training frames only.
  if i==1043:
   hand=[[680,1080],[774,976],[803,843],[836,803],[879,775],[908,792],[943,800],[949,921],[921,1030],[899,1080]]
  else:hand=[[695,1070],[803,946],[809,873],[846,779],[924,750],[965,752],[965,926],[948,1062]]
  mask=np.zeros((1456,1920),'uint8');cv2.fillPoly(mask,[np.int32(hand)],1)
  ok&=remap(mask,uv)==0
  # Reject red belonging to a closer adjacent bottle using sampled ray depths.
  for other,item in q['poses'][phase].items():
   if other==k:continue
   C0=np.array(item['xyz']);tt=np.clip(((C0[:2]-W[:,:,:2])*V[:,:,:2]).sum(2)/(V[:,:,:2]**2).sum(2),0,1)
   dz=V[:,:,2];tt=np.minimum(tt,np.maximum(0,(C0[2]+h*.73-W[:,:,2])/np.maximum(dz,.001)))
   a3=W+tt[:,:,None]*V;ok&=~((np.linalg.norm(a3[:,:,:2]-C0[:2],axis=2)<.0339)&(tt>.002))
  if j==9:ok&=z<.078
  if j==10:ok&=z<.072
  ok&=(near>.06)
 else:
  if j in [4,8,9] and i==0:ok&=(~skin)&(near>.16)
  if j==5:ok&=z>.003
 ok&=~((z>.065)&(b>g-9)&(b>c*.86)&(g>130))
 if phase=='start' and j in [8,9,10,11]:ok&=~((z>.036)&(b>c*.76))
 a=sharp(a,.66 if phase=='start' else .39)
 a=np.where(strong[:,:,None],a*[.96,.96,.95]+[0,0,4],a*[1.03,1.03,1.03])
 alpha=ok*np.clip((dot-.235)/.14,0,1)
 return a,alpha
tiles=[]
for j,k in enumerate(q['poses']['start'],1):
 key=k+'_sleeve';tex=cv2.resize(old(key),(w,t),interpolation=cv2.INTER_CUBIC)
 # Remove ochre skin-coloured fringes. Missing material is red polymer.
 b,g,c=cv2.split(tex);bad=((g>b+9)&(c<1.55*g))|((z>.066)&(b>c*.83))
 tex[bad]=[35,36,164];meta={}
 for phase,i in [('end',1034 if j in [1,2,3,4,5,6,7,9] else 1043),('start',0 if j<=8 else 110)]:
  color,alpha=mount(j,k,phase,i)
  if phase=='start' and j in [9,10,11]:alpha*=.83*(1-sources[k+'_end']/255.)
  sources[k+'_'+phase]=np.rint(alpha*255).astype('uint8')
  meta[phase]=dict(left_frame=i,fraction=float((alpha[z<h*.75]>.4).mean()))
  tex=tex+(color-tex)*alpha[:,:,None]
 write(key,tex);summary[k]=meta
 thumb=cv2.resize(tex.clip(0,255).astype('uint8'),(300,200));cv2.putText(thumb,k,(10,29),0,.7,(245,245,255),2);tiles.append(thumb)
# Obtain a cap print from one visible reference, retain the reddish ink and dark centre, no inserted barcode.
a=old('lidprint');b,g,c=cv2.split(a)
sat=np.clip((b-g-4)*.85,0,12);a=sharp(a,.9)
x,y=np.meshgrid(np.linspace(-1,1,96),np.linspace(1,-1,96));rad=np.hypot(x,y)
mask=(rad>.56)&(rad<.96)&(g<182)
a[mask,2]+=sat[mask]*.8+9;a[mask,0]-=12;a[mask,1]-=8
write('lidprint',a)
tiles.append(cv2.copyMakeBorder(a.clip(0,255).astype('uint8'),52,52,102,102,0))
jpg(E/'surface_uv.jpg',np.vstack([np.hstack(tiles[j:j+4]) for j in range(0,12,4)]))
for name in ['wood','stone','tile']:
 tex=old(name);oh,ow=tex.shape[:2]
 ob=next(it for it in q['room'] if it['skin']==name)
 axis,sign,u,v={'wood':(0,1,1,2),'stone':(2,1,0,1),'tile':(1,-1,0,2)}[name]
 xyz=np.zeros((oh,ow,3),'f');xyz[:,:,u]=np.linspace(-.5,.5,ow);xyz[:,:,v]=np.linspace(.5,-.5,oh)[:,None];xyz[:,:,axis]=sign*.5
 xyz=((xyz*ob['size'])@Rotation.from_euler('xyz',ob['rot']).as_matrix().T+ob['pos']).astype('f')
 x,y,z=xyz.transpose(2,0,1)
 if name=='stone':
  # Fixed stain separately observed at both sides of the sequence. Reinject residual relative to local stone.
  uv=proj(matrix(1043),xyz);a=remap(frames[1043],uv)
  alpha=np.clip(1.6-np.hypot((x-.451)/.024,(y+.061)/.033),0,1)
  resid=np.clip(sharp(a,.4)-cv2.GaussianBlur(a,(0,0),7),-85,20)
  tex+=resid*alpha[:,:,None]*1.3
  sources['stone1043']=np.rint(alpha*255).astype('uint8')
 if name=='wood':
  for i in [714,1034]:
   uv=proj(matrix(i),xyz);a=remap(frames[i],uv)
   b,g,c=cv2.split(a);valid=(g>b+19)&(c>b+33)&(c-g<39)&(c>92)&(g>80)&(c<230)
   valid&=(uv[:,:,0]>4)&(uv[:,:,1]>4)&(uv[:,:,0]<1915)&(uv[:,:,1]<1451)&(z>.008)
   valid&=uv[:,:,1]+uv[:,:,0]*(.78 if i==1034 else .74)<(1522 if i==1034 else 1370)
   alpha=np.minimum(cv2.distanceTransform(valid.astype('uint8'),cv2.DIST_L2,3)/32,1)*valid
   tex+=alpha[:,:,None]*(sharp(a,1.15)-tex)*.95
   sources[name+str(i)]=np.rint(alpha*255).astype('uint8')
 if name=='tile':
  fine=tex-cv2.GaussianBlur(tex,(0,0),6)
  tex=tex+np.clip(fine,-7,7)*.68
 write(name,tex)
np.savez_compressed(E/'surface_layers.npz',**sources)
save(E/'surface_layers.json',dict(overlay=summary,scope='per pixel alpha on existing detail textures. Positive in either overlay may overlap the base, do not add the fractions. No changes to the temporal plane-support test.'))

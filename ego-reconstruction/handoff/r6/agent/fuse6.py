"""Rectify the measured surfaces. Preserve time/eye support, reject foreground and backfaces."""
from bottles import *
from scipy.ndimage import distance_transform_edt
import sys,warnings
from functools import lru_cache
warnings.filterwarnings('ignore',message='All-NaN slice encountered')
stage=sys.argv[1];d=D/stage;q=read(d/'spec.json');out=d/'textures';out.mkdir(exist_ok=True)
H=q['height'];R=q['radius'];records={};data={};maps=[];atlas=[];views=['left','right']
ts=[0,17,52,70,87,104,110,165,220,261,329,439,494,604,659,714,817,887,933,973,1034,1043]
test=[626,643,661,678,695];bt=[0,1,4,104,110,122,1034,1038,1042,1043]
assert set(ts+test+bt)<=set(cal['train'])
detail=stage=='detail';final=stage in ('final','detail')
if detail:
 ts+= [265,269,280,353,357,360,371,377,388,392,396,403,407,410,665,666,668,669,670,672,673,674]
 ts.remove(261);test+=[261]
if final:
 ts=sorted(set(ts+[139,156,191,209,226,243,274,278,296,348,365,382,384,400,417,452,487,504,522,539,556,574,591,608,631,635,639,647,651,655,663,667,671,675,679,683,687,1038]))
 assert set(ts)<=set(cal['train']+read(E/'extra.json')['train'])
 assert set(ts).isdisjoint(test)
@lru_cache(maxsize=136)
def im(i,s):return image(i,s)
def remap(a,uv):return cv2.remap(a,uv.astype('f'),None,cv2.INTER_LINEAR)
def filterbit(a,r=3):return cv2.erode(a.astype('uint8'),np.ones((r,r),'uint8'))>0
def footprint(pts,phase):
 x,y=pts[...,:2].transpose(2,0,1);inside=x*0
 for k,v in q['poses'][phase].items():
  dx=x-v['xyz'][0];dy=y-v['xyz'][1];a=v['axis_rad']
  if v['lying']:
   u=dx*np.cos(a)+dy*np.sin(a);b=dy*np.cos(a)-dx*np.sin(a)
   ok=(u>.002)&(u<H*.72)&(np.abs(b)<.94*R)
  else:ok=dx*dx+dy*dy<(.88*R)**2
  inside[ok]=int(k[1:])
 return inside.astype('uint8')
def plane(name,axis,sign,u,v,w,h):
 ob=next(it for it in q['room'] if it['skin']==name)
 xyz=np.zeros((h,w,3),'f');xyz[:,:,u]=np.linspace(-.5,.5,w);xyz[:,:,v]=np.linspace(.5,-.5,h)[:,None];xyz[:,:,axis]=sign*.5
 xyz=((xyz*ob['size'])@Rotation.from_euler('xyz',ob['rot']).as_matrix().T+ob['pos']).astype('f')
 x,y,z=xyz.transpose(2,0,1);table=name in ['stone','return']
 accept=np.ones_like(x,bool)
 if table:
  accept&=(y<-.022)&(x<1.556)&~((x<.36)&(y>-.042))&(x>-.141)
  area=footprint(xyz,'start');late=footprint(xyz,'end')
 if name=='tile':
  accept&=(x>-.14)&(z>.035)&~((x>.64)&(x<.85)&(z>.238)&(z<.36))&(abs(x-.004)>.007)&(abs(x-.81)>.008)&(abs(z-.37)>.005)&(abs(z-.77)>.005)&(x<1.566)
 if name=='side':accept&=(y>-.505)&(z>.035)&~((y>-.341)&(y<-.18)&(z>.238)&(z<.365))&(abs(z-.37)>.005)
 samples=[];masks=[];validation=[]
 for i in ts+(test if table else []):
  for s in views:
   if final and not table and i not in [0,17,52,70,87,104,110,165,220,261,329,439,494,604,659,714,817,887,933,973,1034,1038,1043]:
    samples.append(np.zeros((h,w,3),'uint8'));masks.append(np.zeros_like(x,bool));continue
   M=matrix(i,s).astype('f')
   with np.errstate(divide='ignore',invalid='ignore'):uv=proj(M,xyz)
   a=remap(im(i,s),uv);b,g,r=cv2.split(a.astype('f'))
   valid=accept&(xyz@M[2,:3]+M[2,3]>.15)&(uv[:,:,0]>7)&(uv[:,:,0]<1912)&(uv[:,:,1]>7)&(uv[:,:,1]<1448)
   if name=='wood':valid&=(r>b+30)&(g>b+17)&(r>g+5)&(r-g<46)&(r>100)&(g>88)&(r<225)
   else:
    valid&=(r-b<12)&(b-r<64)&(r-g<9)&(g-r<35)&(g>94)&(g<209)&(r>85)
    if name=='side':valid&=(r-b<10)&(g<184)
    if table:
     if final:
      # Last possibly occupied instant, established by inspecting the transport sequence.
      times=[-1,539,663,504,400,165,296,55,55,165,296,243] if detail else [-1,556,662,539,439,165,296,55,55,165,296,417]
      valid&=(i>np.array(times)[area])
      valid&=(r-g<6)&(r-b<12)&(g>102)&(g<204)
      mask=cv2.dilate(((r>g*1.39)&(r>b*1.23)&(r>67)).astype('uint8'),np.ones((15,15),'uint8'))
      valid&=(mask==0)
     if i<=17:valid&=area==0
     if i>=973:valid&=late==0
   valid=filterbit(valid,5)
   if i in test:validation.append((a,valid));continue
   masks.append(valid);samples.append(a)
 masks=np.array(masks);a=np.array(samples);del samples
 active=np.where(masks.any((1,2)))[0];masks=masks[active];a=a[active]
 def med(a,m):return np.vstack([np.nanmedian(np.where(mm[...,None],aa.astype('f'),np.nan),axis=0) for aa,mm in zip(np.array_split(a,10,1),np.array_split(m,10,1))])
 # A median over the valid sources suppresses moving shadows. Preserve a real sharp observation on the wood.
 avg=med(a,masks);masks&=(abs(a.astype('f')-avg).max(3)<32)
 whole=np.zeros((2*len(ts),h,w),bool);whole[active]=masks
 count=whole.reshape(len(ts),2,h,w).any(1).sum(0);ok=count>0
 if name=='wood':
  cost=abs(a.astype('f')-avg).mean(3)+np.arange(len(a))[:,None,None]*.04
  index=np.where(masks,cost,1000).argmin(0);j,l=np.indices(count.shape);avg=.73*avg+.27*a[index,j,l]
  avg+=.48*(np.nan_to_num(avg)-cv2.GaussianBlur(np.nan_to_num(avg),(0,0),1.8))
  if final:
   for t in [714,1038,1043]:
    j=np.where(active==ts.index(t)*2)[0]
    if len(j):
     pix=a[j[0]].astype('f');mask=masks[j[0]]
     alpha=cv2.GaussianBlur(mask.astype('f'),(0,0),3)[:,:,None]*mask[:,:,None]*(.67 if detail else .87)
     avg=alpha*(pix+.9*(pix-cv2.GaussianBlur(pix,(0,0),2)))+(1-alpha)*avg
 fallback=np.nanmedian(avg[ok],axis=0)
 dist,near=distance_transform_edt(~ok,return_indices=True);fill=avg[tuple(near)]
 alpha=np.exp(-dist/23)[:,:,None];fill=alpha*fill+(1-alpha)*fallback
 tex=np.where(ok[:,:,None],avg,cv2.GaussianBlur(fill.astype('f'),(0,0),4))
 if final and table:
  # Retain consistent detail, regularize low frequency illumination baked in by specular reflections.
  ref=np.array([156,145,137])+np.tanh((.5-x)*3)[:,:,None]*[10,1,-7]
  broad=cv2.GaussianBlur(tex.astype('f'),(0,0),21)
  high=np.clip(tex-broad,-6,6)*np.clip(count/5,0,1)[:,:,None]
  tex=.44*broad+.56*ref+high
  if detail:tex=.34*broad+.66*ref+high
 if final and name=='tile':
  tex=tex+np.tanh((.54-x)*4)[:,:,None]*[7,0,-5]
 tex=tex.clip(0,255).astype('uint8');cv2.imwrite(str(out/(name+'.png')),tex)
 records[name]=dict(shape=[h,w],ever=float(ok.mean()),distinct2=float((count>=2).mean()),median_bgr=fallback)
 data[name+'_seen']=np.packbits(whole,axis=0)
 if table:
  data[name+'_foot']=area
  def stats(sel):
   comp=[cv2.absdiff(tex,bgr)[sel&(count>=2)&vm] for bgr,vm in validation];diff=np.concatenate(comp)
   return dict(n=int(sel.sum()),paired=int((sel&(count>=2)).sum()),any=int((sel&ok).sum()),validation_n=len(diff),mae=float(diff.mean()) if len(diff) else None)
  records[name]['footprints']={k:stats(area==int(k[1:])) for k in names if (area==int(k[1:])).any()}
  records[name]['under']=stats(area>0)
  graphic=tex.copy()//2;graphic[count==0]=[44,42,39];graphic[count==1]=[60,140,230];graphic[count>=2]=[139,127,51];graphic[(area>0)&(count>=2)]=[86,238,171];graphic[(area>0)&(count<2)]=[113,40,220]
  for k in np.unique(area)[1:]:cv2.drawContours(graphic,cv2.findContours((area==k).astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],-1,(249,252,245),1)
  maps.append(np.vstack([tex,graphic]))
 print(name,records[name]['ever'],fallback,flush=True)
for args in [('stone',2,1,0,1,1236,299),('return',2,1,0,1,302,457),('wood',0,1,1,2,562,744),('tile',1,-1,0,2,944,710),('side',0,-1,1,2,543,689)]:
 plane(*args)
jpg(E/(stage+'_support.jpg'),np.hstack([cv2.copyMakeBorder(maps[0],0,316,0,0,0,value=(39,34,31)),maps[1]]))
@lru_cache(maxsize=18)
def seg(i,s):return np.load(C/f'{s}_{i}_seg.npz')['bits']
w,h=300,200
theta,z=np.meshgrid(np.arange(w)*2*np.pi/w,np.linspace(H,0,h));zz,rr=np.array(q['profile']).T
r=np.interp(z,zz,rr);pts=np.stack([np.cos(theta)*r,np.sin(theta)*r,z],-1)
norm=np.stack([np.cos(theta),np.sin(theta),-np.gradient(r,axis=0)/np.gradient(z,axis=0)],-1)
norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
for j,k in enumerate(names):
 val=[];scores=[]
 for i in bt:
  p=q['poses']['start' if i<500 else 'end'][k];T=np.array(p['R']);W=pts@T.T+p['xyz'];N=norm@T.T
  for s in views:
   M=matrix(i,s);uv=proj(M,W);a=remap(im(i,s),uv);b,g,red=cv2.split(a.astype('f'))
   vec=local(camera(i,s)[2])-W;dist=np.linalg.norm(vec,axis=-1);dot=(N*vec).sum(-1)/dist
   strong=(red>g*1.45)&(red>b*1.25)&(red>55)
   area=cv2.blur(strong.astype('f'),(21,17))
   good=strong|((area>.19)&(abs(g-b)<35)&(red>g*.93)&(red>b*.84))
   if (C/f'{s}_{i}_seg.npz').exists():
    mask=np.unpackbits(seg(i,s)[j],axis=1)
    if mask.sum()>1400:good&=(remap(mask,uv)>0)
   if j in [6,7] and 100<=i<500:good[:]=False
   if final:good&=(strong|((abs(g-b)<24)&(area>.32)&(r*0+red>g*.92)))
   score=np.where((dot>(.38 if final else .29))&(z<H*.76)&good,dot/dist,0)
   scores.append(score);val.append(a)
 scores=np.array(scores);val=np.array(val);seen=scores>0;ok=seen.any(0)
 weight=np.where(scores>=scores.max(0)*.91,scores**5,0)
 tex=(val*weight[...,None]).sum(0)/np.maximum(weight.sum(0)[...,None],1e-8)
 base=np.array([37,36,149]);tex[~ok]=base
 if final:
  main=ok&(tex[:,:,2]>tex[:,:,1]*1.44)
  tex[main]=np.clip(tex[main]*[.92,.94,.91]+[1,2,(18 if detail else 28)],0,255)
  tex[~ok]=[38,36,167]
 tex=(tex+.2*(tex-cv2.GaussianBlur(tex,(0,0),1.15))).clip(0,255).astype('uint8')
 cv2.imwrite(str(out/(k+'_sleeve.png')),tex);data[k+'_seen']=np.packbits(seen,axis=0)
 count=seen.reshape(len(bt),2,h,w).any(1).sum(0);use=z<H*.75
 records[k]=dict(visible=float(ok[use].mean()),distinct2=float((count[use]>=2).mean()),start=float(seen[:12].any(0)[use].mean()),end=float(seen[12:].any(0)[use].mean()))
 a=tex.copy();cv2.putText(a,k,(10,30),0,.73,(242,236,222),2);atlas.append(a)
xx,yy=np.meshgrid(np.linspace(-1,1,96),np.linspace(1,-1,96));p=q['poses']['end']['B04']
top=np.stack([xx*R*.406,yy*R*.406,xx*0+H],-1)@np.array(p['R']).T+p['xyz']
lid=remap(im(1043,'left'),proj(matrix(1043),top))
lid[np.hypot(xx,yy)>.94]=[220,218,213]
cv2.imwrite(str(out/'lidprint.png'),lid)
atlas.append(cv2.copyMakeBorder(lid,52,52,102,102,0,value=(42,42,42)))
jpg(E/(stage+'_uv.jpg'),np.vstack([np.hstack(atlas[j:j+4]) for j in range(0,len(atlas),4)]))
np.savez_compressed(E/(stage+'_support.npz'),**data)
save(E/(stage+'_fusion.json'),dict(plane_times=ts,bottle_times=bt,check_times=test,bitorder='numpy.unpackbits(axis=0)[:2*len(times)], time major, left then right',surfaces=records))

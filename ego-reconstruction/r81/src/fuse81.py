"""Run in a staged recording directory. Plane textures are fused in metric coordinates.
No held image is decoded by this module. Cases supply proposals, not score labels.
"""
from stereo81 import *
from scipy.ndimage import distance_transform_edt
from scipy.optimize import least_squares
import hashlib,warnings
def save(p,x):
 Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=1,allow_nan=False,default=lambda v:v.tolist()),encoding='utf8')
def plane_data(case,q,cams):
 kitchen=case=='sponge'
 frames=[0,314,577] if kitchen else [14,81,162]
 X=[]
 for i in frames:
  g=np.load(f'evidence/depth_{i}.npz')['xyz']
  X.append(g[g[:,:,2]!=0][::8])
 xyz=np.vstack(X)
 a=212 if kitchen else -32.6
 z=-.569 if kitchen else -.380
 wall=.818 if kitchen else .792
 Y=xyz@basis(a)
 mask=(abs(Y[:,1]-wall)<.027)&(Y[:,2]>z+.05)
 if mask.sum()<100:raise ValueError('insufficient wall support')
 # Refine the supplied horizontal reference and wall yaw within a trust region.
 fit=least_squares(lambda v:(xyz[mask]@basis(v[0]))[:,1]-v[1],[a,wall],loss='soft_l1',f_scale=.004,bounds=([a-1.3,wall-.015],[a+1.3,wall+.015]))
 H=Y[abs(Y[:,2]-z)<.015,2];height=float(np.median(H))
 if not np.isfinite(height):raise ValueError('unobserved support')
 yaw,offset=fit.x
 # Anchors expressed in axes of first fit. Keep that frame for the world.
 B=basis(a);t=np.array([0,0,height])
 for eye in ['left','right']:
  for i in q['train']+q['reserved']:
   cams[f'{eye}_{i}']=local_camera(q,i,t,B,eye)
 return dict(basis=B,origin=t,support_samples=len(H),wall_samples=int(mask.sum()),wall_normal_deg=yaw,wall_offset=offset,wall_anchor=wall,wall_fit_med_mm=1000*np.median(abs(fit.fun)),frames=frames)
def project(cam,X):
 t=np.array(cam['T']);P=(X-t[:3,3])@t[:3,:3]@np.array(cam['K']).T
 return (P[...,:2]/np.maximum(P[...,2:],.01)).astype('f')
def mask_person(case,i,im):
 # Optional dense model outputs in original camera coordinates.
 f=Path('evidence')/('exclude_'+str(i)+'.png')
 if f.exists():
  return cv2.resize(cv2.imread(str(f),0),im.shape[1::-1],interpolation=0)>0
 return np.zeros(im.shape[:2],bool)
def atlas(case,q,cams,plan):
 name,axes,depth,box,frames,size=plan
 x0,y0,x1,y1=box;w,h=size
 ax=0;ay=1 if axes=='xy' else 2;az=3-ay
 X=np.zeros((h,w,3),'f');X[:,:,ax]=np.linspace(x0,x1,w);X[:,:,ay]=np.linspace(y1,y0,h)[:,None];X[:,:,az]=depth
 layers=[];visible=[];weights=[]
 for i in frames:
  cam=cams[f'left_{i}'];full=image(case,q,i);uv=project(cam,X)
  rgb=cv2.remap(full,uv,None,cv2.INTER_LINEAR)
  x,y=np.moveaxis(uv,-1,0)/2
  keep=(x>2)&(y>2)&(x<958)&(y<726)
  def rect(l,t,r,b):return (x>=l)&(x<=r)&(y>=t)&(y<=b)
  keep&=~cv2.remap(mask_person(case,i,full).astype('uint8'),uv,None,cv2.INTER_NEAREST).astype(bool)
  b,g,r=cv2.split(rgb.astype('f'))
  if name=='print':
   keep&=~((r>1.08*g)&(r>1.1*b)&(r>39)&(g<185)&(y>407)&(x>210)&(x<830))
   # Exclude cups and hands even where the skin threshold misses white rims.
   for l,t,rr,bb in {0:[(338,355,685,552)],14:[(355,378,535,546),(581,389,690,514)],27:[(365,350,545,533),(574,375,690,520)],54:[(320,316,626,533)],81:[(366,280,610,495)],108:[(365,288,606,504)],135:[(355,335,588,503)],162:[(350,339,582,502)]}.get(i,[]):keep&=~rect(l,t,rr,bb)
   keep&=~((r>b*1.12)&(r>g*1.19)&(y>510)&(x<440))
   keep&=~((g>b*1.4)&(y>530)&(x<418))
   keep&=~((y>468)&(x>279)&(x<715)&(b<g*1.18)&(r>g*.87))
  if name=='tile':
   for points in {0:[(0,69),(118,103),(203,262),(145,260),(75,135),(0,132)],314:[(284,255),(308,78),(380,44),(447,88),(495,226),(414,235),(404,131),(370,119),(338,254)],577:[(299,490),(321,297),(371,267),(458,277),(536,433),(437,441),(425,346),(395,337),(372,482)]}.get(i,[]),:
    if points:
     m=np.zeros((728,960),'uint8');cv2.fillPoly(m,[np.int32(points)],255)
     keep&=~(cv2.remap(m,uv/2,None,0)>0)
   keep&=(x<({0:403,314:632,577:660}[i]))&(r<223)
  if name=='granite':
   keep&=(X[:,:,0]<.435)|(X[:,:,0]>1.23)|(X[:,:,1]<.26)|(X[:,:,1]>.76)
   keep&=~((X[:,:,0]>1.23)&(X[:,:,1]>.605))
   keep&=~((r>1.12*b)&(r>1.1*g))&~((g>r*1.2)&(g>b*1.2))
   if i==0:keep&=~(rect(0,415,745,728)|rect(351,324,630,443))
   if i==314:keep&=~rect(300,420,610,728)
   if i==367:keep&=~rect(100,300,623,728)
  z=np.linalg.norm(X-np.array(cam['T'])[:3,3],axis=2)
  layers.append(rgb);visible.append(keep);weights.append(keep/(.01+z**2))
 ok=np.array(visible);cnt=ok.sum(0);L=np.array(layers,dtype='f')
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');median=np.nanmedian(np.where(ok[...,None],L,np.nan),axis=0)
 err=np.nan_to_num(np.mean(abs(L-median),axis=-1),nan=999.)
 best=np.argmax(np.array(weights)/(1+err*.09),axis=0)
 y,x=np.indices(best.shape);tex=L[best,y,x].astype('uint8');missing=cnt==0
 if missing.all():raise RuntimeError('empty atlas')
 if name=='tile':
  # Copy only repeating motifs, record all inferred pixels as unobserved.
  for dx in [-.407,.407,-.814,.814]:
   n=int(round(dx/(x1-x0)*w))
   select=missing&np.roll(~missing,n,axis=1)&(x-n>=0)&(x-n<w)
   tex[select]=np.roll(tex,n,axis=1)[select];missing[select]=False
 if name=='granite':
  rng=np.random.default_rng(31);clean=tex[cnt>0];tex[missing]=np.median(clean,axis=0)
  for j in range(4):
   src=np.roll(tex,(j+1)*int(.146*w),axis=1);valid=np.roll(~missing,(j+1)*int(.146*w),axis=1)&missing;tex[valid]=src[valid];missing[valid]=False
 if name=='print':
  # Continue the dominant vertical seam and unobserved background colours.
  for dy in [int(h*.17),int(-h*.32),int(h*.46),int(-h*.47)]:
   sel=missing&np.roll(~missing,dy,axis=0)&(y-dy>=0)&(y-dy<h)
   tex[sel]=np.roll(tex,dy,axis=0)[sel];missing[sel]=False
 indices=distance_transform_edt(missing,return_distances=False,return_indices=True)
 t=tex[tuple(indices)]
 f=Path('textures',name+'.png');cv2.imwrite(str(f),t)
 np.savez_compressed('evidence/'+name+'_support.npz',counts=cnt.astype('uint8'),winner=np.where(cnt,best,-1).astype('int8'),observed=np.packbits(ok,axis=-1))
 cv2.imwrite('evidence/'+name+'_coverage.png',np.uint8(np.minimum(cnt*75,255)))
 return dict(file=str(f),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),frames=frames,axes=axes,depth=depth,box=box,observed=float((cnt>=1).mean()),multi=float((cnt>=2).mean()),total=cnt.size,denominator='rectangular atlas, including clipped or out-of-view texels')
def prepare(k):
 cv2.setNumThreads(4)
 Path('textures').mkdir(exist_ok=True);q=load(k);cams={};fit=plane_data(k,q,cams)
 plans=([('print','xy',.0,[-.42,-.18,.544,.416],[0,14,27,54,81,108,135,162],[1024,640])] if k=='cup' else [('tile','xz',.818,[-.09,0,1.51,.82],[0,314,577],[1280,656]),('granite','xy',0.,[-.09,.174,1.51,.818],[0,314,367],[1152,464])])
 data={p[0]:atlas(k,q,cams,p)for p in plans}
 save('registration.json',dict(case=k,raw=q['source']['sha256'],coordinate_fit=fit,cameras=cams,atlases=data,train=q['train'],reserved=q['reserved']))
 print(k,fit,data)
if __name__=='__main__':prepare(sys.argv[1])

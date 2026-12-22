from bottles import *
from scipy.optimize import minimize
from scipy.spatial.distance import pdist
plan=seed()
samples={};rejected=[]
for phase,i,s,keys in viewsets():
 a=image(i,s);M=matrix(i,s)
 masks=np.unpackbits(np.load(C/f'{s}_{i}_seg.npz')['bits'],axis=-1)
 for k in keys:
  v=plan[phase][k];poly=hull(v,M);m=masks[names.index(k)]
  x,y=np.maximum(0,np.int32(poly.min(0))-43);w,h=np.minimum([1920,1456],np.int32(poly.max(0))+44)
  if not m.any() or w<=x:continue
  box=m[y:h,x:w];b,g,r=cv2.split(a[y:h,x:w].astype('f'))
  red=(r>g*1.62)&(r>b*1.51)&(r>58)
  purity=float(red[box>0].mean()) if box.any() else 0
  ref=np.zeros_like(box)
  cv2.fillConvexPoly(ref,np.int32(poly-[x,y]),1)
  frac=float(box.sum()/max(1,ref.sum()))
  if not (.46<=frac<1.28 and purity>.41 and box.sum()>.88*m.sum()) or (i==110 and k in names[:6] and s=='right' and purity<.54):
   rejected.append([i,s,k,purity,frac]);continue
  samples.setdefault((phase,k),[]).append((M,np.array([x,y]),box*255,frac,i,s))
def cost(v,arr,h=.123,r=.033,detail=True):
 if not arr:return 0.
 scores=[]
 for M,offset,mask,frac,*_ in arr:
  p=hull(v,M,h,r,detail)-offset;p=np.int32(np.round(p*16));pred=np.zeros_like(mask)
  cv2.fillConvexPoly(pred,p,255,lineType=cv2.LINE_AA,shift=4)
  inter=cv2.sumElems(cv2.min(mask,pred))[0];union=cv2.sumElems(cv2.max(mask,pred))[0]
  scores.append(1-inter/max(union,1))
 return float(np.mean(scores))
def fit(k,h,r):
 phase,name=k;v0=plan[phase][name];arr=samples.get(k,[])
 def apply(x):return [v0[0]+x[0]*.006,v0[1]+x[1]*.006,v0[2]+(x[2]*.091 if v0[3] else 0),v0[3]]
 n=3 if v0[3] else 2;span=2.7 if v0[3] else (.43 if phase=='end' else .9)
 if not arr:return v0
 def score(x):return cost(apply(x),arr,h,r)+.0018*np.sum(x*x)
 opt=minimize(score,np.zeros(n),method='Powell',bounds=[(-span,span)]*n,options=dict(xtol=.012,maxiter=8))
 return apply(opt.x)
# Estimate the shared profile on the unobstructed and repeatable instances.
ref=[('start',names[j]) for j in [0,1,2,4,5,6,9]]
coarse={k:fit(k,.123,.033) for k in ref}
def shared(x):
 a=[cost(v,samples[k],x[0]*.001,x[1]*.001) for k,v in coarse.items() if k in samples]
 return np.mean(a)+.001*(((x[0]-123)/3)**2+((x[1]-33)/1.5)**2)
opt=minimize(shared,[123.,33.],method='Powell',bounds=[(118,128),(30.5,33.45)],options={'xtol':.025})
h,r=opt.x*.001;print('profile',h,r)
nextplan={p:{k:fit((p,k),h,r) for k in names} for p in plan}
# Keep rigid proxies separated, including the converging rows at the finish.
def distance(v,w):
 def seg(v):
  q=np.array(v[:2])
  if v[3]:return q+np.linspace(.005,h*.70,17)[:,None]*[np.cos(v[2]),np.sin(v[2])]
  return q[None,:]
 a,b=seg(v),seg(w)
 z=(a[:,None]-b[None]).reshape(-1,2);d=np.linalg.norm(z,axis=1);return d.min(),z[d.argmin()]
for phase,items in nextplan.items():
 for _ in range(200):
  for j,v in enumerate(items.values()):
   for w in list(items.values())[:j]:
    dist,dv=distance(v,w)
    if dist<2*r+.0005:
     shift=.501*(2*r+.0005-dist)*dv/dist
     v[:2]=(np.array(v[:2])+shift).tolist();w[:2]=(np.array(w[:2])-shift).tolist()
  if phase=='end':
   for v in items.values():v[1]=min(v[1],-.04-r-.0007)
report={}
for phase,items in nextplan.items():
 for k,v in items.items():
  a=samples.get((phase,k),[]);prev=plan[phase][k];rec=dict(views=[z[-2:] for z in a],initial=1-cost(prev,a,.122,.034,False) if a else None,refined=1-cost(v,a,h,r) if a else None,pose=v)
  report[phase+'_'+k]=rec
  print(phase,k,len(a),np.round(v[:3],4),*[round(t,3) if t is not None else 'n/a' for t in (rec['initial'],rec['refined'])])
save(E/'fit.json',dict(height=h,radius=r,objects=report,rejected=rejected,scope='Training agreement with SAM masks, including partial occlusion and mask bias; no held-out labels.'))
save(E/'refined.json',nextplan);evidence(nextplan,'refined',True,h,r)

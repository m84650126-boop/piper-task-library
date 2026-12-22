"""Reconstruct depth-supported surface topology with no template plane list or scene boxes."""
from depth import *
from bounds import support_mask
from scipy.spatial import cKDTree
def unit(x):return x/np.maximum(1.e-8,np.linalg.norm(x,axis=-1,keepdims=True))
def hands(root):
 x=read('cases.json')[root.name]
 if x['source']!='egodex':return None
 import h5py
 with h5py.File(P(x['file']).with_suffix('.hdf5'))as a:
  return np.stack([v[:,:3,3]for k,v in a['transforms'].items()if any(s in k.lower()for s in ['hand','finger','thumb','wrist','index','forearm'])],axis=1)
def build(root):
 q=guard(root);T,K=poses(root,q);T=T.astype('f');K=K.astype('f')
 pts=[np.load(root/'points'/f'{i}.npy')for i in q['train']]
 h,w=pts[0].shape[:2];K[:2]*=np.array([[w/q['wh'][0]],[h/q['wh'][1]]])
 colors=[cv2.resize(cv2.imread(str(root/'dev'/f'left_{i}.png')),(w,h),interpolation=3)[:,:,::-1].copy()for i in q['train']]
 data=[];tri=[];base=0;valid=[];hands3=hands(root);counts=[]
 for j,(i,p,rgb)in enumerate(zip(q['train'],pts,colors)):
  dist=np.linalg.norm(p-T[j,:3,3],axis=2)
  mask=(p!=0).any(2)&(dist>.15)&(dist<7.)
  if q['registered']:mask&=~support_mask(read(root/'anchor/world.json'),p)
  if hands3 is not None:
   uv,z=project(hands3[i],T[j],K);black=np.zeros_like(mask,'uint8')
   for (x,y),d in zip(uv,z):
    if d>.07 and d<2 and -w<x<2*w and -h<y<2*h:cv2.circle(black,(round(float(x)),round(float(y))),min(70,round(.065*K[0,0]/d)),1,-1)
   mask&=black==0
  votes=np.zeros((h,w),'uint8');conf=np.zeros_like(votes)
  for m in neighbors(T,j,6):
   uv,z=project(p,T[m],K);uv=uv.astype('f')
   compare=cv2.remap(pts[m],uv,None,cv2.INTER_NEAREST)
   field=(z>0.1)&(compare!=0).any(2)
   error=np.linalg.norm(compare-p,axis=2)
   diff=cv2.absdiff(cv2.remap(colors[m],uv,None,cv2.INTER_LINEAR),rgb).mean(2)
   tol=np.clip(.009+.024*z**2,.012,.18)
   votes+=(field&(error<tol)&(diff<34))
   conf+=(field&(error>tol*1.6)&(diff>43))
  mask&=(votes>=1)&(votes*2>=conf)
  counts.append(int(mask.sum()))
  # Cross-frame depth-consistent components, no image fill is promoted to a mesh.
  view=unit(T[j,:3,3]-p)
  dx=np.roll(p,-1,1)-np.roll(p,1,1);dy=np.roll(p,-1,0)-np.roll(p,1,0)
  normal=unit(np.cross(dx,dy));normal*=np.sign((normal*view).sum(2,keepdims=True))
  unstable=(np.linalg.norm(dx,axis=2)+np.linalg.norm(dy,axis=2)>.09*dist)|(np.abs(normal*view).sum(2)<.13)
  normal[unstable]=view[unstable];normal=unit(cv2.blur(normal*mask[...,None],(5,5)))
  sharp=cv2.Laplacian(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),cv2.CV_32F)
  confidence=(.4+votes*.2)*(.6+np.minimum(cv2.blur(abs(sharp),(7,7))*.02,.6))/np.maximum(.3,dist)**.4
  valid.append(mask)
  # Build triangles from supported depth neighborhoods. Vertex sharing is resolved after fusion.
  pids=base+np.arange(h*w).reshape(h,w)
  for step in [2]:
   a=pids[:-step:step,:-step:step].ravel();b=a+step;c=a+step*w;d=c+step
   for f in [np.stack([a,c,b],1),np.stack([b,c,d],1)]:
    sel=mask.ravel()[f-base].all(1);f=f[sel]
    xyz=p.reshape(-1,3)[f-base]
    sz=np.linalg.norm(xyz-np.roll(xyz,1,1),axis=-1).max(1)
    tri.append(f[sz<.009+dist.ravel()[f[:,0]-base]*.037])
  data.append(np.column_stack([p[mask],normal[mask],rgb[mask]/np.float32(255.),dist[mask],confidence[mask],votes[mask],pids[mask]]).astype('f'))
  base+=h*w
 allpts=np.vstack(data);need(len(allpts)>500,'insufficient triangulated observations')
 np.savez(root/'observations.npz',data=allpts,faces=np.vstack(tri).astype('int32'),valid=np.stack(valid))
 save(root/'geometry.json',dict(raw_samples=len(allpts),supported_triangles=sum(map(len,tri)),views=counts,wh=[w,h],depth=sha(root/'observations.npz')))
 print(root,'samples',len(allpts),'triangles',sum(map(len,tri)),flush=True)
def planes(x,seed=84):
 rng=np.random.default_rng(seed);remaining=np.ones(len(x),bool);record=[];lab=np.full(len(x),-1,'int16')
 for _ in range(12):
  pick=np.flatnonzero(remaining)
  if len(pick)<600:break
  candidates=x[rng.choice(pick,(96,3))]
  normals=unit(np.cross(candidates[:,1]-candidates[:,0],candidates[:,2]-candidates[:,0]))
  offsets=(normals*candidates[:,0]).sum(1)
  test=x[rng.choice(pick,min(len(pick),5000))]
  votes=(np.abs(test@normals.T-offsets)<.014).sum(0)*(np.linalg.norm(normals,axis=1)>.9)
  i=votes.argmax();sel=pick[abs(x[pick]@normals[i]-offsets[i])<.014]
  if len(sel)<max(360,.012*len(x)):break
  center=x[sel].mean(0);u=np.linalg.eigh(np.cov((x[sel]-center).T))[1][:,0]
  err=(x[sel]-center)@u;remaining[sel]=False;lab[sel]=len(record)
  record.append(dict(normal=u.tolist(),origin=center.tolist(),points=len(sel),rms_mm=float(np.sqrt(np.mean(err**2))*1000)))
 return record,lab
def fuse(root,d,p):
 z=np.load(root/'observations.npz');a=z['data'];tri=z['faces'];valid=z['valid']
 # Select a real sample per voxel. Retain a budget in all occupied portions of the room.
 eligible=(a[:,11]>=p['min_views'])|(a[:,10]>.65)
 keep0=np.flatnonzero(eligible);v=a[keep0];cell=p['cell'];limit=p['budget']
 for _ in range(10):
  c=np.floor(v[:,:3]/cell).astype('int64')
  key=(c[:,0]*200003+c[:,1])*200003+c[:,2]
  chosen=np.lexsort((-v[:,10],key));ordered=key[chosen];first=np.r_[True,ordered[1:]!=ordered[:-1]]
  count=int(first.sum())
  if count<=limit:break
  cell*=max(1.08,(count/limit)**.43)
 idx=chosen[first];selected=v[idx];x=selected[:,:3].copy()
 block,group=planes(x)
 for i,b in enumerate(block):
  which=group==i;n=np.array(b['normal']);x[which]-=p['snap']*((x[which]-b['origin'])@n)[:,None]*n
 # Stitch only real depth triangles. No faces across unrelated silhouettes.
 mapping=np.full(valid.size,-1,'i');mapping[v[chosen,12].astype(int)]=first.cumsum()-1
 faces=mapping[tri];faces=faces[(faces>=0).all(1)];faces=faces[(np.diff(np.sort(faces,1),axis=1)>0).all(1)]
 if len(faces):
  q=np.sort(faces.astype('int64'),axis=1);key=(q[:,0]*count+q[:,1])*count+q[:,2]
  faces=faces[np.unique(key,return_index=True)[1]]
 dist=cKDTree(x).query(x,k=min(5,len(x)),workers=3)[0][:,-1]
 radii=np.clip(dist*.56,cell*.51,np.minimum(.045,.008+.015*selected[:,9]))
 np.savez(d/'geometry.npz',xyz=x,normal=selected[:,3:6],colors=selected[:,6:9],radius=radii.astype('f'),faces=faces,group=group,votes=selected[:,11].astype('uint8'))
 save(d/'structure.json',dict(points=count,triangles=len(faces),referenced_vertices=int(len(np.unique(faces))),cell_m=cell,planes=block,bounds_1_99=np.percentile(x,[1,99],axis=0).tolist(),geometry=sha(d/'geometry.npz')))
 print(root,d.name,'vertices',count,'faces',len(faces),'planes',len(block),flush=True)
def ply(path,x,rgb,tri):
 head='ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nelement face %d\nproperty list uchar int vertex_indices\nend_header\n'%(len(x),len(tri))
 v=np.empty(len(x),dtype=[('p','<f4',(3,)),('c','u1',(3,))]);v['p']=x;v['c']=np.uint8(np.clip(rgb*255,0,255))
 f=np.empty(len(tri),dtype=[('n','u1'),('index','<i4',(3,))]);f['n']=3;f['index']=tri
 with path.open('wb')as out:out.write(head.encode());v.tofile(out);f.tofile(out)
if __name__=='__main__':
 for r in scenes():
  if guard(r)['registered']==(sys.argv[1]=='reference'):build(r)

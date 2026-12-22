"""Immutable post-hoc tests. Never imported by the training or assessment process."""
from predict import *
from sources import fetch
import tarfile
def footprint(x,f,cam,w,h):
 # Two samples per axis relative to a 640-wide thumbnail. Estimate union by independent 2-D triangle fills.
 # Reject behind-camera and degenerate faces. Measures angular support, not correctness or topology.
 k=np.asarray(cam['K']).copy();k[:2]*=1280./w
 uv,z=project(x,np.asarray(cam['T']),k)
 mask=np.zeros((round(h*1280/w),1280),'uint8')
 if len(f):
  xy=uv[f];ok=(z[f].min(1)>.06)&(xy[:,:,0].max(1)>0)&(xy[:,:,0].min(1)<mask.shape[1])&(xy[:,:,1].max(1)>0)&(xy[:,:,1].min(1)<mask.shape[0])
  ps=np.int32(np.rint(xy[ok]*16))
  for t in ps:cv2.fillConvexPoly(mask,t,255,shift=4)
 return mask
@torch.no_grad()
def test(r,i,out):
 q=guard(r);g=rays(q,q['groups'][i-1]);d=r/('r'+str(i));s=verify(r,d);st=load_state(d);p=s['params'];w,h=q['wh']
 x=st[0].cpu().numpy();faces=np.load(d/'geometry.npz')['faces'];gt=fetch(r,g)
 rec=[]
 for j,(u,e)in enumerate(g,1):
  k=e+'_'+str(u);c=q['cameras'][k];dest=out/r.name;dest.mkdir(exist_ok=True)
  mask=footprint(x,faces,c,w,h);thumb(dest/f'mesh{j}.jpg',mask)
  def render(flat):
   rgb,a=forward(st,gpu(c['T']),gpu(c['K']),w,h,flat=flat)
   a=a[0,:,:,0].cpu().numpy();val=rgb[0].cpu().numpy()[:,:,2::-1]*255/np.maximum(.02,a[:,:,None])
   return u8(val),a
  lit,a=render(False);albedo,_=render(True)
  good=a>.45
  if q['registered']:good&=cv2.imread(str(r/'comparison'/(k+'_mask.png')),-1)[:,:,0]<32760
  def loss(im):return float(cv2.absdiff(gt[u,e],im)[good].mean())if good.any()else None
  for label,val in [('lit',lit),('flat',albedo)]:thumb(dest/(label+str(j)+'.jpg'),np.where(good[:,:,None],val,np.uint8(43)))
  rec.append(dict(mask=float((mask>0).mean()),alpha=float(good.mean()),flat=loss(albedo),lit=loss(lit)))
 return rec
if __name__=='__main__':
 for label in sys.argv[1:]:
  i=int(label);name='diag'+label;out=P(name);out.mkdir(exist_ok=True)
  save(out/'measures.json',{r.name:test(r,i,out) for r in scenes()})
  with tarfile.open(name+'-bundle.tar','w')as t:
   for f in out.rglob('*'):
    if f.is_file():t.add(f,arcname=str(f),recursive=False)
  print(name,sha(name+'-bundle.tar'),flush=True)

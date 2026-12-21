"""One fixed release. Single anonymous absolute test. No parameter search."""
from common import *
import sys,datetime,zipfile
f=F/'release';f.mkdir(exist_ok=True);d=D/'sim';idx=[5,1037];c=C/'release';c.mkdir(exist_ok=True)
if sys.argv[1]=='seal':
 assert not (f/'freeze.json').exists()
 assert not set(idx)&set(cal['dev']+cal['train']+cal['reserved']+read(E/'extra.json')['train']+read(P/'second.json')['indices'])
 assert read(d/'tests.json')['all_pass']
 files=[*sorted(p for p in d.rglob('*') if p.is_file()),P/'release6.py',P/'release.sh',P/'sim6.py',P/'sim6.sh',F/'rubric.md',F/'second/review_lock.json',E/'calibration.json']
 save(f/'freeze.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),indices=idx,model='sim',test='fixed absolute full-frame judgment, previous reviewer and rubric, no refit',files={str(k):sha(k) for k in files}))
 views={};hashes={}
 with zipfile.ZipFile('ref3.zip','w') as arc:
  for s in ['left','right']:
   v=cv2.VideoCapture(str(C/(s+'.h264')))
   for i in range(max(idx)+1):
    assert v.grab()
    if i not in idx:continue
    ok,a=v.retrieve();assert ok;k=f'{s}_{i}';dest=c/(k+'.png')
    cv2.imwrite(str(dest),a,[cv2.IMWRITE_PNG_COMPRESSION,2]);hashes[dest.name]=sha(dest);arc.write(dest,dest.name)
    K,Q,t=camera(i,s);_,b=initgeom();T=np.eye(4);T[:3,3]=local(t);T[:3,:3]=b.T@Q
    views[k]=dict(T=T,K=K,pose='start' if i<500 else 'end')
   v.release()
 save(f/'cameras.json',views);save(f/'hashes.json',hashes)
else:
 assert all(sha(k)==v for k,v in read(f/'freeze.json')['files'].items())
 if sys.argv[1]=='pack':
  hashes={}
  with zipfile.ZipFile('release_images.zip','w') as z:
   for name in read(f/'hashes.json'):
    a=cv2.imread(str(d/name));assert a.shape==(1456,1920,3)
    dest=f/('K_'+name);cv2.imwrite(str(dest),a,[cv2.IMWRITE_PNG_COMPRESSION,4])
    hashes[dest.name]=sha(dest);z.write(dest,dest.name)
  save(f/'anonymous_sha256.json',hashes)
 else:
  stats={}
  for name,h in read(f/'hashes.json').items():
   assert sha(c/name)==h;dst=f/('K_'+name);assert sha(dst)==read(f/'anonymous_sha256.json')[dst.name]
   a=cv2.imread(str(c/name));b=cv2.imread(str(dst));assert np.array_equal(b,cv2.imread(str(d/name)))
   B,G,R=cv2.split(a.astype('f'));mask=(R>1.65*G)&(R>1.5*B)&(R>53)
   err=cv2.absdiff(a,b);stats[name]=dict(full=float(err.mean()),red_mae=float(err[mask].mean()))
  avg={k:float(np.mean([v[k] for v in stats.values()])) for k in ('full','red_mae')}
  save(f/'metrics.json',dict(views=stats,mean=avg));print(avg)

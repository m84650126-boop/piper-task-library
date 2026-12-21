from common import *
import datetime,sys,secrets,zipfile
base=F/'second';mode=sys.argv[1]
if mode=='freeze':
 assert not (base/'freeze.json').exists()
 files=[base/x for x in ['reference.md','reference.json','hashes.json','cameras.json']]
 files+=[F/'rubric.md',F/'freeze.json',F/'review_lock.json',E/'surface_layers.npz',E/'surface_dev.jpg',P/'surface6.py',P/'surface.sh',P/'second.json',P/'reserve2.py',P/'blind2.py',P/'lock2.sh']
 for k in ['detail','surface']:
  d=D/k;files.extend([d/'spec.json',d/'scene.blend',*sorted((d/'textures').glob('*.png'))])
 save(base/'freeze.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(k):sha(k) for k in files}))
else:
 assert all(sha(k)==h for k,h in read(base/'freeze.json')['files'].items())
 if mode=='pack':
  assert not (base/'mapping.json').exists()
  tags=['detail','surface'];secrets.SystemRandom().shuffle(tags);ab=dict(zip('XY',tags));save(base/'mapping.json',ab)
  with zipfile.ZipFile('anon2.zip','w') as z:
   hashes={}
   for name,h in read(base/'hashes.json').items():
    assert sha(C/'second'/name)==h
    for label,k in ab.items():
     a=cv2.imread(str(D/k/name));assert a.shape==(1456,1920,3)
     dst=base/(label+'_'+name);cv2.imwrite(str(dst),a,[cv2.IMWRITE_PNG_COMPRESSION,4])
     hashes[dst.name]=sha(dst);z.write(dst,dst.name)
   save(base/'anonymous_sha256.json',hashes)
 else:
  ab=read(base/'mapping.json');scores={}
  for label,k in ab.items():
   lst={}
   for name,h in read(base/'hashes.json').items():
    assert sha(C/'second'/name)==h
    p=base/(label+'_'+name);assert sha(p)==read(base/'anonymous_sha256.json')[p.name]
    a=cv2.imread(str(C/'second'/name));b=cv2.imread(str(p));assert np.array_equal(b,cv2.imread(str(D/k/name)))
    err=cv2.absdiff(a,b);B,G,R=cv2.split(a.astype('f'));mask=(R>1.65*G)&(R>1.5*B)&(R>53)
    lst[name]=dict(full=float(err.mean()),red_mae=float(err[mask].mean()))
   scores[k]=dict(views=lst,mean={key:float(np.mean([v[key] for v in lst.values()])) for key in ['full','red_mae']})
  save(base/'metrics.json',scores);print(ab,scores)

import sys,secrets,zipfile,datetime
from common import *
mode=sys.argv[1]
if mode=='freeze':
 assert not (F/'freeze.json').exists()
 names=['initial',sys.argv[2]]
 paths=[P/k for k in ('protocol.json','observe.json','render_locked.py','blind6.py','blender6.py','compose6.py','review.json','fuse6.py','select.json')]
 paths.extend([F/'rubric.md',F/'reference.json',F/'reference.md',E/'hashes.json',E/'calibration.json',P/'review2.json',P/'extra6.py',P/'bottles.py',P/'fit6.py',E/'extra.json',E/'refined.json',E/'fit.json'])
 paths.extend([P/'review3.json',P/'common.py',P/'segment.py',P/'axes.py',P/'anchors.py',P/'decode.py'])
 assert sha(F/'rubric.md')==read(P/'protocol.json')['rubric']
 for n in names:
  d=D/n;paths.extend([d/'scene.blend',d/'spec.json',*sorted((d/'textures').glob('*.png')),E/(n+'_dev.json')])
 save(F/'freeze.json',dict(models=names,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p):sha(p) for p in paths}))
else:
 lock=read(F/'freeze.json');assert all(sha(k)==v for k,v in lock['files'].items())
 if mode=='pack':
  assert not (F/'mapping.json').exists()
  names=lock['models'].copy();secrets.SystemRandom().shuffle(names);anon=dict(zip('AB',names))
  save(F/'mapping.json',anon)
 else:anon=read(F/'mapping.json')
 photos=F/'views';photos.mkdir(exist_ok=True);results={};manifest={}
 if mode=='pack':archive=zipfile.ZipFile('anon.zip','w')
 for i in cal['reserved']:
  for s in ('left','right'):
   name=f'{s}_{i}.png';p=C/'sealed'/name
   assert sha(p)==read(E/'hashes.json')[name]
   (photos/name).write_bytes(p.read_bytes())
   for label,n in anon.items():
    fn=label+'_'+name;dst=photos/fn
    src=cv2.imread(str(D/n/name))
    assert src.shape==(1456,1920,3)
    if mode=='pack':
     cv2.imwrite(str(dst),src,[cv2.IMWRITE_PNG_COMPRESSION,4]);archive.write(dst,fn);manifest[fn]=sha(dst)
    else:
     assert sha(dst)==read(F/'anonymous_sha256.json')[fn]
     assert np.array_equal(src,cv2.imread(str(dst)))
     a=cv2.imread(str(p));err=cv2.absdiff(a,src)
     def red(im):
      b,g,r=cv2.split(im.astype('f'));return (r>1.65*g)&(r>1.5*b)&(r>53)
     u,v=red(a),red(src)
     results.setdefault(n,{})[name]=dict(full=float(err.mean()),red_mae=float(err[u].mean()),red_iou=float((u&v).sum()/(u|v).sum()))
 if mode=='pack':archive.close();save(F/'anonymous_sha256.json',manifest)
 else:
  avg={k:{key:np.mean([r[key] for r in a.values()]) for key in ['full','red_mae','red_iou']} for k,a in results.items()}
  a,b=lock['models'];change=1-avg[b]['full']/avg[a]['full']
  save(F/'metrics.json',dict(views=results,mean=avg,improvement=change,passed=bool(change>=.05)));print(avg,change)

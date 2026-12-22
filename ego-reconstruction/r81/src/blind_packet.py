import cv2,shutil,tarfile
from repair import *
cv2.setNumThreads(2)
for k,c in [('cup','X'),('sponge','Y')]:
 root=P(k);b=P('blind')/c
 s=read(root/'selection.json');d=root/path(s['active']);q=read(root/'registration.json')
 assert s['binding']['mesh']==sha(d/'scene.blend')
 key=read(root/'evidence'/(k+'_cal.json'))['hashes']
 for j,i in enumerate(q['reserved'][:2]):
  for m,e in enumerate(['left','right']):
   fn=e+'_'+str(i)+'.png'
   for name,f in [('reference',root/'evaluation/private'/fn),('candidate',d/fn)]:
    if name=='reference':assert key[fn]==sha(f)
    o=b/name/(str(j*2+m+1)+'.jpg');o.parent.mkdir(parents=True,exist_ok=True)
    img=cv2.imread(str(f));assert img.shape[:2]==(1456,1920)
    cv2.imwrite(str(o),cv2.resize(img,(1440,1092),interpolation=3),[1,95])
shutil.copy('r8/evaluation/rubric.md','blind/')
with tarfile.open('blind.tgz','w:gz')as z:z.add('blind')

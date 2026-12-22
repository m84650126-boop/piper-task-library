import json,sys,cv2,numpy as np,hashlib,shutil
from pathlib import Path
k=sys.argv[1];E=Path('evidence');C=Path('cache')/k
cal=json.loads((E/f'{k}_cal.json').read_text())
idx=cal['reserved'];N=cal['N']
assert idx==[3,N-4,6,N-7]
bad={i+d for i in idx for d in (-1,0,1)}
assert not bad.intersection(cal['train'])
private=Path('evaluation')/'private';private.mkdir(exist_ok=True)
for i in idx:
 for eye in ('left','right'):
  p=C/f'{eye}_{i}.png'
  if p.exists():shutil.move(p,private/p.name)
  assert hashlib.sha256((private/p.name).read_bytes()).hexdigest()==cal['hashes'][p.name]
imgs=[]
for i in cal['train']:
 a=cv2.imread(str(C/f'left_{i}.png'))
 a=cv2.resize(a,(420,318),interpolation=cv2.INTER_AREA)
 cv2.putText(a,str(i),(12,28),0,.85,(30,235,255),2);imgs.append(a)
while len(imgs)%4:imgs.append(np.zeros_like(imgs[0]))
cv2.imwrite('contact.jpg',np.vstack([np.hstack(imgs[i:i+4]) for i in range(0,len(imgs),4)]))
print(k,N,cal['train'],idx)

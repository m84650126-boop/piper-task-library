from stereo import *
import zipfile
k,stage=sys.argv[1:];p=A/'results'/k/stage
m={};rows=[]
with zipfile.ZipFile(f'{k}_{stage}.zip','w')as z:
 for s in ['start','end']:
  i=read(p/'spec.json')['views'][s+'_0_left']['index'];a=cv2.resize(img(k,read(E/f'{k}_cal.json'),i),(960,728),interpolation=3);b=cv2.imread(str(p/f'{s}_0_left.png'))
  e=cv2.absdiff(a,b);m[s]=dict(mae=e.mean(),ref=np.median(a,axis=(0,1)),prediction=np.median(b,axis=(0,1)));print(k,s,m[s])
  rows.append(np.hstack([cv2.resize(v,(600,455),interpolation=3) for v in (a,b)]))
 path=E/f'{k}_{stage}';save(path.with_suffix('.json'),m);cv2.imwrite(str(path.with_suffix('.jpg')),np.vstack(rows),[1,95])
 for f in [path.with_suffix('.json'),path.with_suffix('.jpg')]:z.write(f,f.relative_to(A))

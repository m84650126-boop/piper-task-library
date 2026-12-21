from stereo import *
import zipfile
protocol=read(A/'agent/protocol.json')
def schedule(k):
 q=read(E/(k+'_cal.json'));N=q['N']
 seen=set(q['reserved']+q['train']+[9,N-10])
 out=[]
 for x in protocol['offsets']:
  ids=[x,N-1-x]
  if not seen.intersection(ids):
   seen.update(ids);out.append(ids)
 return out
if __name__=='__main__':
 n=int(sys.argv[1])
 with zipfile.ZipFile(f'refs{n}.zip','w') as z:
  for k in sys.argv[2:]:
   q=read(E/(k+'_cal.json'));assert sha(A/'input'/(k+'.mcap'))==q['source']['sha256']
   ids=schedule(k)[n-1];print(k,n,ids)
   d=A/'audit'/f'r{n}'/k/'reference';d.mkdir(parents=True,exist_ok=False)
   for side in ['left','right']:
    cap=cv2.VideoCapture(str(C/k/(side+'.h264')))
    for i in range(ids[-1]+1):
     assert cap.grab()
     if i not in ids:continue
     ok,x=cap.retrieve();assert ok and x.shape==(1456,1920,3)
     for suffix,y in [('',x),('_half',cv2.resize(x,(960,728),interpolation=3))]:
      f=d/(str(ids.index(i)+1)+side[0].upper()+suffix+'.jpg');assert cv2.imwrite(str(f),y,[1,98]);z.write(f,f.relative_to(A))
    cap.release()
   save(d/'frames.json',dict(indices=ids,source=q['source']['sha256'],order=['1L','1R','2L','2R'],round=n,policy=sha(A/'agent/protocol.json')))
   z.write(d/'frames.json',(d/'frames.json').relative_to(A))

from pathlib import Path
import cv2,hashlib,os,json,numpy as np,zipfile
from mcap.reader import make_reader
from mcap_protobuf.decoder import DecoderFactory
C=Path(os.environ['C']);E=Path('evidence')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prot=Path('agent/protocol.json');spec=json.loads(prot.read_text());p=Path('input/source.mcap')
assert sha(p)==spec['sha256']
meta={s:[] for s in ['left','right']};K={};vt={s:[] for s in meta};raw={s:(C/(s+'.h264')).open('wb') for s in meta}
with p.open('rb') as f:
 for _,ch,m,o in make_reader(f,decoder_factories=[DecoderFactory()]).iter_decoded_messages():
  if not ch.topic.startswith('/sensor/camera/head_'):continue
  s,t=ch.topic.split('head_')[-1].split('/')
  if s not in meta:continue
  if t=='video':
   assert o.format=='h264'
   raw[s].write(o.data);vt[s].append(m.log_time)
  if t=='intrinsic':
   assert not o.D and (o.width,o.height)==(1920,1456)
   if s in K:assert np.allclose(K[s],o.K)
   K[s]=list(o.K)
  if t=='extrinsic':
   a=o.transforms[0];assert a.parent_frame_id=='world';meta[s].append([m.log_time,*[getattr(a.translation,k) for k in 'xyz'],*[getattr(a.rotation,k) for k in 'xyzw']])
for s in meta:raw[s].close();assert vt[s]==[a[0] for a in meta[s]]
assert vt['left']==vt['right']
N=len(vt['left']);reserved=[i%N for i in spec['reserved_indices']];dev=[i%N for i in spec['dev']]
print('frames',N,'K',K,'reserved',reserved,'baseline',np.median(np.linalg.norm(np.array(meta['left'])[:,1:4]-np.array(meta['right'])[:,1:4],axis=1)))
survey=list(np.rint(np.linspace(0,N-1,20)).astype(int).tolist());assert set(survey).isdisjoint(reserved)
idx=sorted((set(np.rint(np.linspace(0,N-1,61)).astype(int).tolist()+survey+dev+[1,4,9,12,18,25,32,40,N-2,N-6,N-10,N-14,N-18,N-26,N-32,N-40])-set(reserved)))
calib=dict(N=N,K=K,T=meta,dev=dev,train=sorted(set(idx)-set(dev)),reserved=reserved,sha=sha(p),protocol=sha(prot))
(E/'calibration.json').write_text(json.dumps(calib))
sealed=C/'sealed';sealed.mkdir(exist_ok=True)
hashes={};cells=[]
with zipfile.ZipFile('reference.zip','w') as z:
 for s in meta:
  cap=cv2.VideoCapture(str(C/(s+'.h264')))
  for i in range(N):
   assert cap.grab()
   if i not in idx+reserved:continue
   ok,a=cap.retrieve();assert ok and a.shape==(1456,1920,3)
   name=s+'_'+str(i)+'.png';dest=(sealed if i in reserved else C)/name
   cv2.imwrite(str(dest),a,[cv2.IMWRITE_PNG_COMPRESSION,2]);hashes[name]=sha(dest)
   if i in reserved:z.write(dest,name)
   if s=='left' and i in survey:
    b=cv2.resize(a,(384,291),interpolation=cv2.INTER_AREA);cv2.putText(b,str(i),(8,24),0,.7,(10,255,50),2);cells.append(b)
  cap.release()
(E/'hashes.json').write_text(json.dumps(hashes,indent=2))
cv2.imwrite('survey.jpg',np.vstack([np.hstack(cells[i:i+4]) for i in range(0,20,4)]),[1,92])
print('decoded',len(idx))

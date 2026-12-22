import os,json,hashlib,cv2,numpy as np,zipfile
from pathlib import Path
from mcap.reader import make_reader
from mcap_protobuf.decoder import DecoderFactory
C=Path(os.environ['C']);E=Path('evidence')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources=json.loads(Path('input/origins.json').read_text());cv2.setNumThreads(3)
with zipfile.ZipFile('survey.zip','w') as zip:
 for key,source in sources.items():
  raw=Path('input')/(key+'.mcap');assert sha(raw)==source['sha256']
  d=C/key;d.mkdir(exist_ok=True);T={'left':[],'right':[]};K={};video={s:[] for s in T}
  streams={s:open(d/(s+'.h264'),'wb') for s in T}
  with raw.open('rb') as f:
   for _,ch,m,o in make_reader(f,decoder_factories=[DecoderFactory()]).iter_decoded_messages():
    if not ch.topic.startswith('/sensor/camera/head_'):continue
    s,t=ch.topic.split('head_')[-1].split('/')
    if s not in T:continue
    if t=='intrinsic':assert not o.D;K[s]=list(o.K);wh=[o.width,o.height]
    if t=='extrinsic':
     a=o.transforms[0];T[s].append([m.log_time,*[getattr(a.translation,k) for k in 'xyz'],*[getattr(a.rotation,k) for k in 'xyzw']])
    if t=='video':streams[s].write(o.data);video[s].append(m.log_time)
  N=len(T['left']);tr=[round((N-1)*j/12) for j in range(13)];te=[3,N-4,6,N-7]
  assert not set(tr)&set(te) and N>100 and video['left']==video['right']
  cal=dict(N=N,wh=wh,train=tr,reserved=te,K=K,T=T,source=source,hashes={});thumb=[]
  print(key,N,wh,tr,te,K['left'][:6],flush=True)
  for s in T:
   streams[s].close();assert video[s]==[a[0]for a in T[s]]
   v=cv2.VideoCapture(str(d/(s+'.h264')))
   for i in range(N):
    assert v.grab()
    if i not in tr+te:continue
    ok,a=v.retrieve();assert ok;fn=f'{s}_{i}.png';dest=d/fn;cv2.imwrite(str(dest),a,[16,1]);cal['hashes'][fn]=sha(dest)
    if i in tr and s=='left':
     b=cv2.resize(a,(300,228),interpolation=3);cv2.putText(b,key+str(i),(4,19),0,.52,(35,248,235),2);thumb.append(b)
     if i in (tr[0],tr[-1],tr[6]):
      t=d/f'{key}_{i}.jpg';cv2.imwrite(str(t),a,[1,96]);zip.write(t,t.name)
   v.release()
  f=E/(key+'_cal.json');f.write_text(json.dumps(cal));zip.write(f,f.name)
  f=E/(key+'_survey.jpg');cv2.imwrite(str(f),np.vstack([np.hstack([thumb[j]for j in ids]) for ids in ((0,1,3,4),(6,8,10,12))]),[1,93]);zip.write(f,f.name)

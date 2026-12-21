"""Decode original media in one pass. Keep the holdout folder separate."""
from pathlib import Path
import json, hashlib,sys
import cv2,numpy as np
from review import save,sha,read,need,rigid
cv2.setNumThreads(3)

def split(job):
    rounds=job['rounds']
    held=sum(rounds,[])
    train=job['train']
    need(all(len(a)>=3 for a in rounds) and rounds and len(train)>=2,'split size')
    need(len(set(held))==len(held) and not set(held)&set(train+job['history']),'holdout reuse')
    need(all(type(i)==int and i>=0 for i in train+held),'frame number')
    return set(train),set(held)
def camera(job):
    fx,fy,cx,cy=job['K']
    need(min(fx,fy)>0,'intrinsics')
    return np.array([[fx,0,cx],[0,fy,cy],[0,0,1.]])
def decode(spec,root):
    job=read(spec)
    train,held=split(job)
    root.mkdir(exist_ok=False,parents=True)
    W,H=job['size'];K=camera(job)
    for tag in ('train','held'):(root/tag).mkdir()
    save(root/'plan.json',job)
    outputs=[]
    for side,name in enumerate(job['media']):
        source=spec.parent/name['file']
        need(sha(source)==name['sha256'],'video digest')
        cap=cv2.VideoCapture(str(source))
        need(cap.isOpened(),'video')
        maps=None
        if 'fisheye' in job:
            p=spec.parent/job['fisheye']['file']
            need(sha(p)==job['fisheye']['sha256'],'calibration digest')
            d=read(p)
            maps=cv2.fisheye.initUndistortRectifyMap(camera(dict(K=[d[k] for k in ('fx','fy','cx','cy')])),
                np.array([d['k'+str(i)] for i in range(1,5)]),np.eye(3),K,(W,H),cv2.CV_32FC1)
        i=0;frames={};unique=set()
        while True:
            ok,x=cap.read()
            if not ok:break
            if i in train or (side==0 and i in held):
                a=cv2.remap(x,*maps,cv2.INTER_LINEAR) if maps else cv2.resize(x,(W,H),interpolation=cv2.INTER_AREA)
                path=('train' if i in train else 'held')+f'/{side}_{i}.png'
                need(cv2.imwrite(str(root/path),a,[cv2.IMWRITE_PNG_COMPRESSION,1]),'frame output')
                frames[path]=sha(root/path)
                if i in held:unique.add(frames[path])
            i+=1
        cap.release()
        need(i==job['length'] and max(train|held)<i,'decode length')
        if side==0:
            need(len(unique)==len(held) and not unique.intersection(h for n,h in frames.items() if n.startswith('train/')),'duplicate pixels')
        outputs.append(dict(decoded=i,sha256=name['sha256'],files=frames))
    save(root/'receipt.json',dict(plan=sha(spec),media=outputs))
    print('Decoded',i,'per stream, train',len(train),'held',len(held),flush=True)
class Run:
    def __init__(self,root):
        self.root=Path(root)
        self.job=read(self.root/'plan.json')
        self.receipt=read(self.root/'receipt.json')
        self.train,self.held=split(self.job)
        self.K=camera(self.job)
    def frame(self,i,right=0,held=False):
        need(i in (self.held if held else self.train),'data split')
        name=('held' if held else 'train')+f'/{right}_{i}.png'
        need(sha(self.root/name)==self.receipt['media'][right]['files'][name],'frame drift')
        return cv2.imread(str(self.root/name))
    def view(self,i,C):
        rigid(C)
        return dict(frame=i,size=self.job['size'],K=self.job['K'],c2w=C.tolist())
    def make(self,round_no,views,out,asset):
        j=self.job;ids=j['rounds'][round_no-1]
        need(ids==[v['frame'] for v in views],'wrong round')
        save(out/'render/job.json',dict(asset_sha256=sha(asset),samples=j.get('samples',8),
            train=j['train'],prior_reviews=j['history']+sum(j['rounds'][:round_no-1],[]),views=views,receipt=sha(self.root/'receipt.json')))
        refs=out/'refs';refs.mkdir()
        rows=[]
        for n,i in enumerate(ids,1):
            self.frame(i,held=True)
            p=refs/f'r{n}.png';p.write_bytes((self.root/f'held/0_{i}.png').read_bytes())
            rows.append(dict(frame=i,sha256=sha(p)))
        save(refs/'refs.json',dict(views=rows))
if __name__=='__main__':decode(*map(Path,sys.argv[1:]))

"""Adapt authorized R23 workspace or a minimal, locally staged subset. No network calls."""
from pathlib import Path
import argparse, hashlib, json, shutil
import cv2,numpy as np

def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d): p.write_text(json.dumps(d,indent=2),'utf8')
def prepare(root,dest):
    r=root/'deliverables/ego_r23_harness'
    protocol=read(r/'protocol.json')
    reserved={'B':[73,154,274],'D':[37,203,278]}
    for k,ids in reserved.items():
        case=dest/k
        render=case/'render'
        refs=case/'refs'
        render.mkdir(exist_ok=False,parents=True)
        refs.mkdir()
        asset=r/f'scenes/{k}/initial.blend'
        if sha(asset)!=read(asset.parent/'scene.json')['blend']:raise ValueError('R23 scene changed')
        shutil.copyfile(asset,render/'final.blend')
        cal=root/f'deliverables/ego_r17_fidelity/geometry/{k}.npz'
        if sha(cal)!=dict(protocol['sources'][k])['calibration']:raise ValueError('calibration drift')
        K,C=[np.load(cal)[name] for name in ['K','C']]
        K=np.diag([.5,.5,1])@K
        prior=sum(protocol['reviews'][k],[])
        used=protocol['train'][k]
        if set(ids)&set(prior+used):raise ValueError('reused frame')
        if k=='B':
            tab=np.array(read(r/'geometry/lid.json')['rows'])
            if not set(tab[:,0]).issubset(set(used)):raise ValueError('pose source leak')
        views=[];evidence=[]
        old=root/'deliverables/ego_r22_identification'
        frozen=dict(read(old/f'visual/{k}0_frames.json'))
        for n,i in enumerate(ids,1):
            a=root/f'work/ego_r22/{k}/{i:04}.png'
            if sha(a)!=frozen[i]:raise ValueError('reference mismatch')
            h,w=cv2.imread(str(a)).shape[:2]
            shutil.copyfile(a,refs/f'r{n}.png')
            row=dict(frame=i,size=[w,h],K=[K[0,0],K[1,1],K[0,2],K[1,2]],c2w=C[i].tolist())
            if k=='B':
                # The lid is closed in the transfer phase. Only the chassis and hinge roots can move.
                j=np.searchsorted(tab[:,0],i)
                if j==0 or j==len(tab):raise ValueError('unbracketed pose')
                transforms=[]
                for t in tab[j-1:j+1]:
                    u=t[4:12].reshape(4,2)
                    xy=np.array([[-.175,.1175,0],[.175,.1175,0],[.175,-.1175,0],[-.175,-.1175,0]])
                    ok,rvec,_=cv2.solvePnP(xy,u.copy(),K,None)
                    if not ok:raise ValueError('pose')
                    R=C[int(t[0]),:3,:3]@cv2.Rodrigues(rvec)[0]
                    transforms.append((t[0],R,t[1:4]))
                (l,A,x),(h2,B,y)=transforms
                s=(i-l)/(h2-l)
                L,_,V=np.linalg.svd((1-s)*A+s*B)
                T=np.eye(4);T[:3,:3]=L@V
                T[:3,3]=(1-s)*x+s*y-T[:3,:3]@np.array([0,-.0065,.02655])
                hinge=np.eye(4);hinge[:3,3]=[0,.111,.023]
                row.update(local_rigid={'Free chassis':T.tolist(),'Hinge axis':hinge.tolist()},pose_sources=[int(l),int(h2)])
            views.append(row)
            evidence.append(dict(frame=i,file=f'r{n}.png',sha256=frozen[i]))
        write(render/'job.json',dict(asset_sha256=sha(asset),samples=12,train=used,prior_reviews=prior,views=views))
        write(refs/'refs.json',dict(case=k,source=sha(cal),views=evidence))
    write(dest/'A.json',dict(status='BLOCK',reason='No verified mapping from the metric design asset to the three held-out camera poses. No synthetic camera substitution.'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('dest',type=Path)
    args=p.parse_args();prepare(args.root,args.dest)

"""One-call entry for a new sequence. Pinhole intrinsics in full-resolution pixels."""
import argparse
from pathlib import Path
import cv2,numpy as np
from review import read,save,need,sha,packet
from video import Run,decode,split
from pipeline25 import rebuild

def schedule(length,prior=(),rounds=1,stride=5):
    need(1<=rounds<=8 and length>24*rounds and stride>=1,'short sequence or stride')
    held=[];ban=set(prior)
    for r in range(rounds):
        batch=[]
        for t in (.20,.48,.79):
            target=int(length*(t+r*.011))
            options=[i for i in range(4,length-4) if i not in ban]
            need(options,'no unused view')
            i=min(options,key=lambda n:abs(n-target));batch.append(i)
            ban.update(range(i-2,i+3))
        held.append(batch)
    train=[i for i in range(0,length,stride) if i not in ban]
    need(len(train)>=4,'insufficient training data')
    return train,held

def media(p):
    return dict(file=str(p.resolve()),sha256=sha(p))
def prepare(args):
    video=args.video;root=args.output
    cap=cv2.VideoCapture(str(video))
    ok,a=cap.read();need(ok,'no first frame')
    n=1
    while cap.grab():n+=1
    cap.release()
    prior=read(args.prior) if args.prior else []
    train,rounds=schedule(n,prior,args.rounds,args.stride)
    h,w=a.shape[:2]
    W,H=args.size or (w,h)
    K=args.K
    if args.profile=='factory':
        need(args.fisheye is not None,'factory requires fisheye calibration')
        W,H=456,256;K=[170.,170.,228.,128.]
    else:
        need(K is not None,'supply calibrated K')
        K=[K[0]*W/w,K[1]*H/h,K[2]*W/w,K[3]*H/h]
    j=dict(media=[media(video)],size=[W,H],K=K,train=train,rounds=rounds,length=n,history=prior,
           samples=args.samples,keyframes=args.keyframes,voxel_m=args.voxel)
    if args.calibration:j['calibration']=media(args.calibration)
    if args.fisheye:j['fisheye']=media(args.fisheye)
    if args.tracker:j['tracker']=args.tracker
    if args.right:
        need(args.stereo is not None and args.calibration is not None,'calibrated stereo')
        j['media'].append(media(args.right));rig=read(args.stereo)
        for key in ('right_from_left','right_K'):j[key]=rig[key]
    split(j)
    root.mkdir(parents=True,exist_ok=False)
    save(root/'plan.json',j)
    decode(root/'plan.json',root/'data')
    return Run(root/'data')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path);p.add_argument('output',type=Path)
    for name in ['right','calibration','fisheye','stereo','seed','prior']:
        p.add_argument('--'+name,type=Path)
    p.add_argument('--K',type=float,nargs=4);p.add_argument('--size',type=int,nargs=2)
    p.add_argument('--tracker',choices=['hinge','stack'])
    p.add_argument('--profile',choices=['auto','factory','hinge','stack'],default='auto')
    for key,d in [('stride',5),('samples',8),('rounds',1),('keyframes',16)]:p.add_argument('--'+key,type=int,default=d)
    p.add_argument('--voxel',type=float,default=.009)
    args=p.parse_args()
    if args.profile in ('hinge','stack'):need(args.calibration,'camera poses required')
    run=prepare(args)
    out=args.output/'trial1'
    rebuild(run,args.profile,1,out,args.seed)
    packet([out],args.output/'blind1')
if __name__=='__main__':main()

"""Visualize a sealed Gaussian field independently from a training workspace. No image retrieval."""
from pathlib import Path as P
import sys,os,json
sys.path.insert(0,str(P(__file__).resolve().parent/'code'))
from light import *
def main():
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('asset',type=P,help='directory containing radiance.npz')
 parser.add_argument('camera',type=P,help='split.json or camera JSON with T, K, wh')
 parser.add_argument('out',type=P)
 parser.add_argument('--key',help='name in cameras for a split file')
 parser.add_argument('--flat',action='store_true')
 parser.add_argument('--flip',action='store_true')
 args=parser.parse_args();q=read(args.camera);cam=q['cameras'][args.key]if args.key else q
 w,h=q['wh'];st=load_state(args.asset);key=st[-1].clone()
 if args.flip:key[:3]*=-1
 with torch.no_grad():
  color,a=forward(st,gpu(cam['T']),gpu(cam['K']),w,h,flat=args.flat,light=key)
  out=torch.cat([color[0]/a[0].clamp_min(.02),a[0]],-1)
  need(cv2.imwrite(str(args.out),np.uint8(np.clip(out.cpu().numpy()[:,:,[2,1,0,3]]*255,0,255))),'write failed')
if __name__=='__main__':main()

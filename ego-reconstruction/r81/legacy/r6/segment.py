from bottles import *
import torch
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor
ck=Path(os.environ['ASSETS'])/'input/large.pt'
assert sha(ck)=='2647878d5dfa5098f2f8649825738a9345572bae2d4350a2468587ece47dd318'
m=SAM2ImagePredictor(build_sam2('configs/sam2.1/sam2.1_hiera_l.yaml',str(ck),device='cuda',apply_postprocessing=False))
plan=seed();records={};vis=[]
with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16):
 for phase,i,s,keys in viewsets():
  a=image(i,s);M=matrix(i,s);ix=f'{s}_{i}';items=plan[phase]
  crop=(575,250,1920,1330) if phase=='start' else (340,430,1210,1180)
  x,y,w,h=crop;corner=np.array([x,y]);m.set_image(cv2.cvtColor(a[y:h,x:w],cv2.COLOR_BGR2RGB))
  masks=np.zeros((11,1456,1920),'uint8');records[ix]={}
  for k in keys:
   v=items[k];poly=hull(v,M);q=proj(M,points(v))
   obs=(q[:,0]<w-4)&(q[:,0]>x+4)&(q[:,1]>y+4)&(q[:,1]<h-4)
   if obs.sum()<2:continue
   pts=q[obs]
   box=np.r_[poly.min(0)-6,poly.max(0)+6].clip([x,y,x,y],[w,h,w,h])
   others=np.array([proj(M,points(items[j]))[1] for j in keys if j!=k])
   near=others[np.linalg.norm(others-pts.mean(0),axis=1)<180]
   labels=np.r_[np.ones(len(pts)),np.zeros(len(near))].astype('i')
   ps=np.vstack([pts,near])-corner
   pred,conf,_=m.predict(point_coords=ps.astype('f'),point_labels=labels,box=(box-np.tile(corner,2)).astype('f'),multimask_output=True)
   sim=np.zeros((h-y,w-x),'uint8');cv2.fillConvexPoly(sim,np.int32(poly-corner),1)
   score=[float(.64*c+.36*np.logical_and(p,sim).sum()/np.logical_or(p,sim).sum()) for c,p in zip(conf,pred)]
   j=np.argmax(score);masks[names.index(k),y:h,x:w]=pred[j]>0
   records[ix][k]=dict(score=score,selected=int(j),area=int(pred[j].sum()))
   cv2.drawContours(a,cv2.findContours(pred[j].astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],-1,(88,239,40),2,offset=tuple(corner))
   cv2.polylines(a,[np.int32(poly)],True,(15,177,255),1)
  np.savez_compressed(C/(ix+'_seg.npz'),bits=np.packbits(masks,axis=-1))
  if s=='left' and i in [0,110,1043]:
   x,y={0:(920,380),110:(680,380),1043:(390,430)}[i]
   vis.append(cv2.resize(a[y:y+720,x:x+1000],(706,508)))
  print(ix,len(records[ix]))
save(E/'sam.json',records);jpg(E/'segment.jpg',np.vstack(vis))

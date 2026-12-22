"""Image prompts proposed by the visual model on development frames. Explicitly isolate identity tests."""
from stereo81 import *
import os,torch,hashlib
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor
ck=Path('../input/large.pt');assert hashlib.sha256(ck.read_bytes()).hexdigest()=='2647878d5dfa5098f2f8649825738a9345572bae2d4350a2468587ece47dd318'
pred=SAM2ImagePredictor(build_sam2('configs/sam2.1/sam2.1_hiera_l.yaml',str(ck),device='cuda',apply_postprocessing=False))
jobs={k:{int(i):q for i,q in v.items()}for k,v in json.loads((Path(os.environ['EGO_DECISIONS'])/'seg.json').read_text()).items()}
case=sys.argv[1];q=load(case);stats={};parts=Path('evidence/instances');parts.mkdir(exist_ok=True)
with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16):
 for i,queries in jobs[case].items():
  im=cv2.resize(image(case,q,i),(960,728),interpolation=3)
  pred.set_image(im[:,:,::-1].copy());stats[i]={}
  for name,points in queries.items():
   pts=np.array(points).reshape(-1,2);neg=np.array([v[:2]for k,v in queries.items() if k!=name])
   masks,scores,_=pred.predict(point_coords=np.vstack((pts,neg)),point_labels=np.r_[np.ones(len(pts)),np.zeros(len(neg))],multimask_output=True)
   valid=np.flatnonzero((masks.mean((1,2))>.00045)&(masks.mean((1,2))<.045))
   if not len(valid):stats[i][name]={'rejected':True};continue
   z=valid[scores[valid].argmax()];m=masks[z].astype('uint8');x,y,w,h=cv2.boundingRect(m)
   stats[i][name]=dict(box=[x,y,w,h],area=int(m.sum()),confidence=float(scores[z]))
   cv2.imwrite(str(parts/f'{i}_{name}.png'),m*255)
   cv2.drawContours(im,cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],-1,(80,225,245),2)
  cv2.imwrite(str(parts/f'{i}.jpg'),im)
Path('evidence/segments.json').write_text(json.dumps(stats,indent=2))
print(stats)

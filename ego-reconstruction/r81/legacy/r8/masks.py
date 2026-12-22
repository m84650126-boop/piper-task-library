from stereo import *
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor
import torch,zipfile
w=Path(os.environ['ASSETS'])/'input/large.pt'
assert sha(w)=='2647878d5dfa5098f2f8649825738a9345572bae2d4350a2468587ece47dd318'
pred=SAM2ImagePredictor(build_sam2('configs/sam2.1/sam2.1_hiera_l.yaml',str(w),device='cuda',apply_postprocessing=False))
out=[];stats={}
with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16),zipfile.ZipFile('mask.zip','w') as z:
 for k,entries in read(A/'agent/prompts.json').items():
  q=read(E/(k+'_cal.json'))
  for ix,sets in entries.items():
   i=int(ix);im=cv2.resize(img(k,q,i),(960,728),interpolation=3);pred.set_image(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));res=[];s=[]
   v=im.copy()
   for j,p in enumerate(sets):
    p=np.reshape(p,(-1,2));m,sc,_=pred.predict(point_coords=p,point_labels=np.ones(len(p)),multimask_output=True)
    good=np.where((m.mean((1,2))<(.64 if j>=6 else .28))&(m.mean((1,2))>.001))[0]
    t=good[np.argmax(sc[good])] if len(good) else np.argmax(sc)
    b=m[t].astype(bool);s.append([float(sc[t]),int(b.sum())]);res.append(b)
    col=[(30,70,250),(210,175,22),(91,221,70),(220,24,211),(61,136,255),(245,214,150),(236,130,130)][j];v[b]=v[b]*.45+np.array(col)*.55
   stats[k+ix]=s
   f=E/f'{k}_{i}_mask.npz';np.savez_compressed(f,bits=np.packbits(res,axis=-1));z.write(f,str(f.relative_to(A)))
   out.append(cv2.resize(v,(360,273),interpolation=3))
 f=E/'masks.jpg';cv2.imwrite(str(f),np.vstack([np.hstack(out[i:i+2])for i in range(0,len(out),2)]),[1,94]);z.write(f,str(f.relative_to(A)))
 save(E/'masks.json',stats);z.write(E/'masks.json','evidence/masks.json')

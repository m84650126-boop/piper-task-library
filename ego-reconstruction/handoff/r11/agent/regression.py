"""Old reviews are development data. Test only local regressions here, never award independent review points."""
import numpy as np,cv2,json,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];E=O/'evidence'
def frame(k,name,i):
 p=E/(k+'_feedback')/name if name in ('reference','anonymous')else E/(k+'_'+name)
 x=cv2.imread(str(p/(i+'_half.jpg')))
 assert x is not None,p
 return x.astype(float)
def rail(im,x):
 rgb=im[:,x]
 mask=rgb[:,2]-np.maximum(rgb[:,0],rgb[:,1])>32
 y=np.where(mask)[0]
 runs=[(int(s[0]),int(s[-1]))for s in np.split(y,np.where(np.diff(y)>1)[0]+1)if len(s)>=2 and 547<=s[0]<=620 and s[-1]<628]
 if len(runs)<2:return dict(height=None,runs=runs)
 return dict(height=runs[-1][1]-runs[0][0]+1,runs=runs)
def trim(im):
 y=np.mean(im[:97,2:27,:],(1,2))
 top=float(np.median(y[:6]));floor=float(np.median(y[65:95]));dark=float(np.min(y[7:54]))
 result=dict(wall=round(top,1),skirting=round(dark,1),floor=round(floor,1))
 result.update(separated=bool(min(top,floor)-dark>25 and min(top,floor)>59))
 return result
def mae(x,y):return round(float(np.mean(abs(x-y))),3)
def run(k,stage):
 results={}
 for side in ['L','R']:
  n='1'+side
  old=frame(k,'anonymous',n);real=frame(k,'reference',n);new=frame(k,stage,n)
  if k=='shelf':
   x=463 if side=='L' else 420;h=22 if side=='L'else 21
   measures=[rail(im,x)for im in (real,old,new)]
   # Manual reference extent at the anti-aliased boundary was pre-registered in R9 feedback.
   ratio=measures[-1]['height']/h if measures[-1]['height'] else None
   measures.append(dict(ratio=ratio,reference_height=h,x=x))
   s=np.s_[615:639,325:496] if side=='L'else np.s_[615:635,204:420]
   check=ratio is not None and .8<=ratio<=1.2 and mae(real[s],new[s])<mae(real[s],old[s])
  else:
   measures=[trim(im)for im in (real,old,new)]
   s=np.s_[0:96,0:45]
   check=measures[-1]['separated'] and mae(real[s],new[s])<mae(real[s],old[s])
  results[n]=dict(check=check,measurements=measures,roi_old=mae(real[s],old[s]),roi_new=mae(real[s],new[s]),old=mae(real,old),new=mae(real,new))
 return dict(stage=stage,scene=k,passed=all(r['check'] for r in results.values()),eyes=results)
if __name__=='__main__':
 k,stage=sys.argv[1:];r=run(k,stage)
 (E/f'{k}_{stage}_check.json').write_text(json.dumps(r,indent=2))
 print(k,stage,r['passed'],[(a['measurements'][-1],a['roi_old'],a['roi_new'])for a in r['eyes'].values()])
 if not r['passed']:sys.exit(2)

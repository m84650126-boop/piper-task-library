"""Evaluate the two fitted views without external image data. Run in the project root."""
from pathlib import Path as P
import json,numpy as np,cv2
r=json.loads(P('calibration.json').read_text())
results=[]
for i in [0,1]:
 def sample(path):
  return cv2.resize(cv2.imread(str(path)),(1160,870),interpolation=cv2.INTER_AREA)
 v=sample('source%d.jpg'%(i+1))
 w=sample('photo%d.png'%(i+1))
 a=[q[-1] for q in r['calibration_points']if q[0]==i]
 results.append(dict(camera=i+1,mae_rgb_255=float(cv2.absdiff(v,w).mean()),mean_original=v.mean(axis=(0,1))[::-1].tolist(),mean_cycles=w.mean(axis=(0,1))[::-1].tolist(),landmarks=len(a),fitted_structural_px_median=float(np.median(a)),p90=float(np.percentile(a,90))))
print(results);P('comparison.json').write_text(json.dumps(results,indent=2))


"""Independent evidence writer. Access held images only after the submitted blend and metrics are frozen."""
from common82 import *
import tarfile,cv2,shutil,numpy as np
cv2.setNumThreads(3)
def pair_points(a,b):
 sift=cv2.SIFT_create(2000);u,x=sift.detectAndCompute(a,None);v,y=sift.detectAndCompute(b,None)
 if x is None or y is None:return {}
 hits=cv2.BFMatcher().knnMatch(x,y,k=2)
 err=[np.linalg.norm(np.subtract(u[m.queryIdx].pt,v[m.trainIdx].pt))for row in hits if len(row)==2 for m,n in [row] if m.distance<.68*n.distance]
 return dict(count=len(err),median=float(np.median(err)) if err else None,p90=float(np.percentile(err,90)) if err else None)
def pack(index):
 tag='r'+str(index);o=P('audit')/tag
 o.mkdir(parents=True,exist_ok=True)
 shutil.copyfile('code/rubric.md',o/'rubric.md');meta={}
 for root in case_dirs():
  d=root/tag;seal=read(d/'seal.json');q=read(root/'split.json')
  need(sha(root/'split.json')==seal['split'] and q['protocol']==sha('code/protocol.json'),'holdout provenance')
  for n,h in seal['files'].items():need(sha(d/n)==h,'modified candidate')
  v=q['groups'][index-1];pairs=views(v);captured={};records=[]
  for e,path in read(root/'private.json').items():
   need(sha(path)==q['streams'][e],'input mismatch');f=cv2.VideoCapture(path)
   for i in range(max(v)+1):
    need(f.grab(),'short stream')
    if (i,e)in pairs:captured[(i,e)]=f.retrieve()[1]
   f.release()
  for j,(t,e) in enumerate(pairs):
   fn=e+'_'+str(t)+'.png'
   a=captured[(t,e)];b=cv2.imread(str(d/fn));need(a.shape==b.shape,'camera size')
   rec=dict(frame=t,eye=e,reference_raw=hashlib.sha256(a.tobytes()).hexdigest(),render=sha(d/fn),full=float(cv2.absdiff(a,b).mean()),sparse_diagnostic=pair_points(a,b))
   for group,im in [('reference',a),('candidate',b)]:
    file=o/root.name/group/(str(j+1)+'.jpg');file.parent.mkdir(exist_ok=True,parents=True)
    need(cv2.imwrite(str(file),cv2.resize(im,None,fx=.625,fy=.625,interpolation=3),[1,95]),'cannot write')
    rec[group+'_jpeg']=sha(file)
   records.append(rec)
  meta[root.name]=dict(seal=sha(d/'seal.json'),views=records)
 save('rounds/'+tag+'_metrics.json',meta)
 with tarfile.open(tag+'.tgz','w:gz')as tar:tar.add(o,arcname=tag)
if __name__=='__main__':pack(int(sys.argv[1]))

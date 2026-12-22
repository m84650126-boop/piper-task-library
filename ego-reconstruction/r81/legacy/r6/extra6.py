from common import *
idx=list(range(631,691,4))+[265,269,280,353,357,360,371,377,388,392,396,403,407,410,665,666,668,669,670,672,673,674]
idx=sorted(set(idx)-set(cal['dev']+cal['reserved']+cal['train']+[626,643,661,678,695]))
info={};rows=[]
for s in ('left','right'):
 v=cv2.VideoCapture(str(C/(s+'.h264')))
 for i in range(max(idx)+1):
  assert v.grab()
  if i not in idx:continue
  ok,a=v.retrieve();assert ok
  path=C/f'{s}_{i}.png';cv2.imwrite(str(path),a,[cv2.IMWRITE_PNG_COMPRESSION,1]);info[path.name]=sha(path)
 v.release()
for i in (243,261,274,278,296,365,382,400,487,504,522,539,556,574,591,*idx):
 a=cv2.resize(image(i),(256,194),interpolation=cv2.INTER_AREA);cv2.putText(a,str(i),(5,19),0,.55,(34,255,54),2);rows.append(a)
while len(rows)%5:rows.append(np.zeros_like(rows[-1]))
jpg(E/'more_times.jpg',np.vstack([np.hstack(rows[j:j+5]) for j in range(0,len(rows),5)]))
save(E/'extra.json',dict(train=idx,hashes=info))

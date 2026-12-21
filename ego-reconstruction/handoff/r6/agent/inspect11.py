from common import *
q=read(D/'final'/'spec.json')
pts=np.array([q['poses']['start'][k]['xyz'] for k in ['B10','B11']])
rows=[]
for i in [165,209,226,243,261,274,278,296,348,365,382,384,400,417,435,452,469,487,504,522,539,556,608,631,635,639,647,655,663,667,671]:
 for s in ['left','right']:
  u=np.rint(proj(matrix(i,s),pts)).astype(int);x,y=u[1]
  if not(0<x<1920 and 0<y<1456):continue
  a=image(i,s);cv2.circle(a,(x,y),27,(26,250,245),2)
  t=cv2.copyMakeBorder(a,95,95,95,95,0)[y:y+190,x:x+190]
  cv2.putText(t,s[0]+str(i),(4,17),0,.55,(26,240,250),2);rows.append(t)
while len(rows)%6:rows.append(np.zeros_like(rows[-1]))
jpg(E/'b11.jpg',np.vstack([np.hstack(rows[j:j+6]) for j in range(0,len(rows),6)]))

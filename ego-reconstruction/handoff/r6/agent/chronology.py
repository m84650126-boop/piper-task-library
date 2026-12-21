from common import *
q=read(D/'final'/'spec.json');rows=[]
for j,(start,indices) in enumerate([(1,[539,556,631,647]),(2,[655,659,663,667]),(3,[504,522,539,631]),(4,[400,417,439,487]),(5,[104,165,220,243]),(6,[243,261,274,365]),(7,[0,17,104,110]),(8,[0,17,104,110]),(9,[122,139,165,226]),(10,[243,274,365,400]),(11,[243,261,274,365])]):
 k='B%02d'%start;pose=q['poses']['start'][k];p=np.array(pose['xyz'])+np.array(pose['R'])[:,2]*(.045 if pose['lying'] else 0);p[2]=0
 for i in indices:
  s='left';x,y=np.rint(proj(matrix(i,s),p)).astype(int);a=image(i,s)
  if 0<x<1920 and 0<y<1456:
   cv2.circle(a,(x,y),26,(38,244,235),2);t=cv2.copyMakeBorder(a,62,62,85,85,0)[y:y+124,x:x+170]
  else:t=np.zeros((124,170,3),'uint8')
  cv2.putText(t,k+' / '+str(i),(3,15),0,.47,(16,248,250),1);rows.append(t)
jpg(E/'sequence.jpg',np.vstack([np.hstack(rows[j:j+4]) for j in range(0,len(rows),4)]))

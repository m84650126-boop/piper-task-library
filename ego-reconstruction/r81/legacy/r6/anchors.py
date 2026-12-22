from common import *
def observe(i):
 L=np.float32(read(P/'observe.json')['landmarks'][str(i)])
 def img(s):return cv2.cvtColor(image(i,s),cv2.COLOR_BGR2GRAY)
 a=img('left');b=img('right')
 res=[]
 for x,y in L.astype(int):
  r=min(17,x-1,y-1)
  xx=max(x-184,0);yy=max(y-1-r,0)
  block=a[y-r:y+r+1,x-r:x+r+1];region=b[yy:y+28+r,xx:x-24+r]
  if region.shape[1]<=2*r:res.append([0,0,0]);continue
  resp=cv2.matchTemplate(region,block,cv2.TM_CCOEFF_NORMED)
  _,v,_,(u,w)=cv2.minMaxLoc(resp);res.append([xx+r+u,yy+r+w,v])
 R=np.array(res)
 xyz=stereo(i,L,R[:,:2]);err=np.linalg.norm(proj(projection(i,'right'),xyz)-R[:,:2],axis=1)
 print(i);print(np.round(np.c_[xyz,R[:,2],err],4))
 return dict(L=L,R=R,xyz=xyz,err=err)
save(E/'anchors.json',{i:observe(i) for i in [0,1043,110]})

from common import *
refs=read(P/'observe.json')
names=['B%02d'%j for j in range(1,12)]
# Red sleeve, rolled shoulder, smoked neck, cap in metres.
def profile(h=.123,r=.033,detail=True):
 q=[(0,.81),(.002,.93),(.005,.976),(.009,1),(.027,.995),(.046,.99),(.062,.992),(.075,1),(.080,.996),(.084,.975),(.087,.908),(.090,.8),(.092,.64),(.093,.54),(.095,.501),(.098,.485),(.099,.50),(.101,.49),(.1012,.467),(.103,.466),(.104,.455),(.105,.466),(.121,.466),(.1225,.44),(.123,.405)] if detail else [(0,.985),(.089,.985),(.09,.524),(.123,.524)]
 return np.array(q)*[h/.123,r]
def axes(v):
 a=v[2];c=np.cos(a);s=np.sin(a)
 if v[3]:return np.array([[-s,0,c],[c,0,s],[0,1,0.]])
 return np.array([[1.,0,0],[0,1.,0],[0,0,1.]])
def pos(v,r=.033):
 return np.array([v[0],v[1],r if v[3] else 0])
def hull(v,M,h=.123,r=.033,detail=True):
 p=profile(h,r,detail);t=np.arange(24)*np.pi/12
 xyz=np.stack([p[:,1,None]*np.cos(t),p[:,1,None]*np.sin(t),p[:,0,None]+0*t],-1).reshape(-1,3)
 return cv2.convexHull(proj(M,xyz@axes(v).T+pos(v,r)).astype('f')).reshape(-1,2)
def points(v,h=.123,r=.033):
 return np.array([[0,0,z*h] for z in [.16,.45,.68,.918]])@axes(v).T+pos(v,r)
def seed():
 start=[]
 for q in refs['lyingBaseCap']:
  a,b=intersect(0,q,2,.033)
  angle=np.arctan2(*(b-a)[:2][::-1]);start.append([*a[:2],angle,1])
 for i,xy in [(0,refs['earlyCaps']),(110,[[1585,781],[1590,956]])]:
  for p in intersect(i,xy,2,.123):start.append([*p[:2],0,0])
 end=[[*a[:2],0,0] for a in intersect(1043,refs['laterCaps'],2,.123)]
 return dict(start=dict(zip(names,start)),end=dict(zip(names,end)))
def viewsets():
 return [('start',i,s,names if i!=110 else names[:6]+names[8:]) for i in (0,1,4,110) for s in ['left','right']]+[('end',i,s,names) for i in [1038,1042,1043] for s in ['left','right']]
def evidence(plan,name,detail,h=.123,r=.033):
 rows=[]
 for phase,i,s,(x,y,w,hh) in [('start',0,'left',(920,380,1000,720)),('start',110,'left',(680,380,1000,720)),('end',1043,'left',(390,430,1000,720))]:
  a=image(i,s);M=matrix(i,s)
  for k,v in plan[phase].items():
   if i==110 and k in names[6:8]:continue
   poly=np.int32(np.round(hull(v,M,h,r,detail)));cv2.polylines(a,[poly],True,(46,231,249),2)
   cv2.putText(a,k,tuple(np.int32(poly.mean(0))),0,.57,(43,255,92),2)
  rows.append(cv2.resize(a[y:y+hh,x:x+w],(760,547)))
 jpg(E/(name+'.jpg'),np.vstack(rows))
if __name__=='__main__':
 init=seed();save(E/'seed.json',init);evidence(init,'seed',False,.122,.034)

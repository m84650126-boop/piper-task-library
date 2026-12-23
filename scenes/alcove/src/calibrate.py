"""Two uncalibrated observations. +Z up, +Y towards the back, X origin at bay joint 6.
All input points are in a 3669-wide working copy of the photo. No held-out test."""
import numpy as np,json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from pathlib import Path
L=Path(__file__).resolve().parents[1];W=3669;H=W*.75
U=[[253,554,856,1163,1472,1785,2100,2419,2742,3066,3393],[272,527,781,1037,1293,1549,1807,2064,2323,2583,2844,3105,3367]]
D=[[264,560,859,1162,1467,1775,2084,2397,2713,3032,3351,3676],[256,513,769,1030,1292,1553,1816,2078,2340,2603,2864,3127,3393]]
# Manually labelled seams. Approximate pixel coordinates in the supplied images.
edges=[[[665,661],[1202,1221],[1730,1782],[2183,2247],[2242,2299],[1654,1686]],[[908,870],[1350,1322],[1804,1780],[2203,2186],[2257,2240],[1732,1712]]]
def rot(a):
 R=Rotation.from_rotvec(a[3:6]).as_matrix()@np.array([[1,0,0],[0,0,-1],[0,1,0]])
 return R
def proj(X,a):
 P=(np.array(X)-a[:3])@rot(a)
 return P[...,:2]*[a[6],-a[6]]/(-P[...,2:])+[W/2,H/2]
def pl(a,pixel,ax,t):
 v=rot(a)@np.array([(pixel[0]-W/2)/a[6],(H/2-pixel[1])/a[6],-1])
 return a[:3]+v*(t-a[ax])/v[ax]
def evalx(x):
 a,b=x[:7],x[7:14];pitch,h,u0,u1,uy,back,toe,ty,cap=x[14:]
 loss=[];obs=[]
 for i,A in enumerate([a,b]):
  e=edges[i]
  def add(q,uv,name,weight=1.):
   m=proj(q,A);loss.extend((m-uv)*weight)
   obs.append([i,name,list(uv),m.tolist(),float(np.linalg.norm(m-uv))])
  for k,arr in enumerate([U[i],D[i]]):
   for j,xx in enumerate(arr):
    t=j/(len(arr)-1);z=(j-6)*pitch
    for source,v,dz,y in ([('upper',0,u1,uy),('upperBottom',1,u0,uy)] if k==0 else [('worktop',2,h,-.018),('lower',3,toe,0)]):
     u=(1-t)*e[v][0]+t*e[v][1];off=0 if k or i else (u-660)*(-.000014*(xx-W*.5)-.008)
     add([z,y,dz],[xx+off,u],source)
  for j in [0,12] if i else [0]:
   add([(j-6)*pitch,ty,0],[D[i][int(j)],e[4][int(j>0)]],'skirt',.65)
  for j in [0,12]:
   add([(j-6)*pitch,back,h],[[[578,1656],[3572,1687]],[[537,1730],[3110,1713]]][i][int(j>0)],'back',.85)
  add([0,uy,cap],[[2101,542],[1807,804]][i],'header',.6)
 # Outlet center pair at common wall
 for left,right in [([1195,1429],[1081,1524]),([2794,1449],[2458,1516])]:
  loss.extend(proj(pl(a,left,1,back),b)-right)
 loss.extend([(pitch-.56)*4000,(h-.95)*75,(u0-1.9)*28,(u1-2.86)*18,(uy-.05)*50,(back-.89)*24,(toe-.108)*99,(ty-.045)*120,(a[-1]-b[-1])*.15,(a[-1]-2460)/35])
 return np.array(loss),obs
if __name__=='__main__':
 x0=np.array([-.52,-4.4,1.6,0.,0.,0.,2480,.04,-5.3,1.67,.03,0.,0.,2480,.56,.95,1.9,2.86,.07,.68,.108,.05,3.08])
 sol=least_squares(lambda x:evalx(x)[0],x0,loss='soft_l1',f_scale=4,x_scale='jac',max_nfev=180)
 x=sol.x;err,log=evalx(x);print(x.round(5))
 print('error',np.percentile([row[4]for row in log],[50,90,100]))
 for i,A in enumerate((x[:7],x[7:14])):
  print(i)
  for q in ([[609,1683],[961,1683],[1342,1672],[1694,1706],[1860,1677],[2220,1706],[2786,1715],[3104,1730]]if not i else [[565,1762],[865,1756],[1204,1736],[1510,1759],[1654,1738],[1960,1750],[2442,1746],[2685,1754]]):
   print(q,pl(A,q,2,x[15]).round(3))
  for q in ([[1195,1429],[2794,1449]]if not i else [[1081,1524],[2458,1516]]):print('plug',pl(A,q,1,x[19]).round(3))
 data=dict(params=x.tolist(),calibration_points=log,working_width=W,median_px=float(np.median([row[4]for row in log])),cameras=[dict(position=A[:3].tolist(),rotation=rot(A).tolist(),lens=A[6]*36/W)for A in [x[:7],x[7:14]]])
 (L/'calibration.json').write_text(json.dumps(data,indent=2))


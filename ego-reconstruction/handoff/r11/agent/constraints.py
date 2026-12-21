"""Reusable feedback primitives for calibrated views. Only previous review coordinates are accepted here."""
from design import *
import design as d
def apply_context(k):
 x=read(E/(k+'_findings.json'));assert x['scene']==k
 active={t['group'] for t in x['actions'] if t['active']}
 return active
def camera_key(code):
 state,slot,side=code
 a=d.plan['views'][('start' if state=='1' else 'end')+'_'+slot+'_'+('left' if side=='L' else 'right')]
 assert a['index'] not in [9,d.N-10]
 K=np.asarray(a['K']);T=np.asarray(a['T']);return K,T[:3,:3],T[:3,3]
def observe(code,x):
 K,M,o=camera_key(code);p=(np.asarray(x)-o)@M@K.T;return p[...,:2]/p[...,2:]/2
def intersect(code,u,v,z,axis=2):
 K,M,o=camera_key(code);ray=M@np.linalg.solve(K,[2*u,2*v,1]);return o+(z-o[axis])/ray[axis]*ray
def line(code,x,front,z):
 a,b=observe(code,[[-1,front,z],[1,front,z]])
 return a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
def registration(sections,initial,lower,upper,sigma):
 # Solve in metres under metric priors. Candidate/target rows are always in the same image basis.
 def errors(p):
  y1,z1,y0,z0=p
  return np.array([[line(c,x,y1,z1)-a,line(c,x,y0,z0)-b]for c,x,a,b in sections])
 def f(p):
  e=errors(p)
  return np.r_[e.ravel(),np.diff(e,axis=1).ravel()*2,(p-initial)/sigma]
 r=least_squares(f,np.clip(initial,lower,upper),bounds=(lower,upper),loss='soft_l1',f_scale=1.5)
 assert r.success
 return r.x,dict(rows=sections,old=initial,fit=r.x,before=errors(initial),after=errors(r.x),units='m and pixels at 960 x 728')
def remove(*prefix):
 shapes=d.plan['shapes'];shapes[:]=[s for s in shapes if not s['name'].startswith(prefix)]
def tube(n,a,b,r,c,**kw):
 a=np.array(a);b=np.array(b);uz=normalize(b-a)
 ux=normalize(np.cross(uz,[0,0,1]if abs(uz[2])<.99 else [0,1,0]));uy=np.cross(uz,ux)
 add(n,(a+b)/2,[r,np.linalg.norm(b-a)+.001],c,kind='cylinder',a=np.stack([ux,uy,uz],axis=1),b=0,**kw)
def cord(n,points,r,c,**kw):
 for j in range(len(points)-1):tube(n+str(j),points[j],points[j+1],r,c,**kw)

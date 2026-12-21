"""Port of the R19.1 bimanual controller. Servo references are computed once from the initial hinge frame."""
from common import *
from math import ceil
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
import mujoco as mj
DT=.02
J=np.r_[0:6,8:14];U=np.r_[0:6,7:13];GRIP=np.array([6,13])
sides=('left','right')
limits=read(HERE/'limits.json')
def init(m,d,u):
 d.ctrl[:]=u
 for i,a in enumerate(u):
  mj.mj_initCtrlHistory(m,d,i,None,np.full((m.actuator_history[i,0],1),a))
 mj.mj_forward(m,d)

def discover(m,q):
 d=mj.MjData(m);d.qpos[:]=q;mj.mj_forward(m,d)
 i=m.joint('hinge').id
 require(np.allclose(d.xaxis[i],[1,0,0],atol=1e-6),'expected registered hinge')
 sizes=m.geom('lid').size
 return dict(type='hinge',hinge=i,span=float(2*sizes[1]),width=float(2*sizes[0]),start=float(q[-1]),pivot=d.xanchor[i].copy(),contacts=['lid'])
def goals(p,side,tilt=130,spread=.104):
 sign=2*side-1
 if p['type']=='hinge':
  x,y,z=p['pivot'];span=p['span']-.002
  def edge(t,off,up=0):
   u=p['start']-t
   return [x+sign*min(.486*p['width'],spread),y+span*np.cos(u)-off,z+span*np.sin(u)-.006+up,sign*80,tilt,sign*79]
  a=edge(0,.043,.026)
  return np.array([a,edge(0,.04),edge(p.get('travel',.37),.014),a]),.024
 raise ValueError("only revolute supported")

def solve(m,d,side,p,last=None):
 lo,hi=np.array(limits[sides[side]])
 lo=np.maximum(lo,m.jnt_range[side*8:side*8+6,0])+.004
 hi=np.minimum(hi,m.jnt_range[side*8:side*8+6,1])-.004
 phi=p[5]
 W=Rotation.from_euler('ZYZ',[180*side+phi,p[4],-p[3]+phi],degrees=True).as_matrix()
 b=d.body(sides[side]+'_link6')
 def err(q):
  d.qpos[side*8:side*8+6]=q;mj.mj_kinematics(m,d)
  Rb=b.xmat.reshape(3,3)
  return np.r_[b.xpos+.1425*Rb[:,2]-p[:3],.1*Rotation.from_matrix(W.T@Rb).as_rotvec()]
 r=least_squares(err,np.clip([0,1.6,-1,0,1,.05] if last is None else last,lo,hi),bounds=(lo,hi),gtol=2e-10,max_nfev=42)
 if np.linalg.norm(r.fun)>.00030:raise ValueError('IK')
 return r.x

def plan(m,q0,p,rate=1.):
 d=mj.MjData(m);d.qpos[:]=q0
 for tilt,width in [(130,.104),(132,.106),(128,.099),(136,.094),(122,.11),(140,.09)]:
  try:
   path=[goals(p,i,tilt,width) for i in range(2)]
   z=np.array([g[0] for g in path]);last=[None,None]
   def sample(pos):
    for i in range(2):last[i]=solve(m,d,i,pos[i],last[i])
    return np.r_[last[0],path[0][1],last[1],path[1][1]]
   start=sample(z[:,0]);initial=np.r_[q0[:7],q0[8:15]];initial[GRIP]*=2
   seq=[initial]*22;phase=['settle']*22
   def piece(q,label,least):
    f=CubicSpline(np.linspace(0,1,len(q)),q)
    y=np.linspace(0,1,101);speed=abs(f(y*y*(3-2*y),1)[:,U]*6*y[:,None]*(1-y[:,None])).max()
    n=ceil(rate*max(least,speed/.61)/DT);u=np.arange(1,n+1)/n
    seq.extend(f(u*u*(3-2*u)));phase.extend([label]*n)
    hold=30 if label=='contact' else 8
    seq.extend([seq[-1]]*hold);phase.extend(['hold']*hold)
   piece([initial,start],'approach',1.1)
   for i in range(z.shape[1]-1):
    pts=[seq[-1]]+[sample((1-a)*z[:,i]+a*z[:,i+1]) for a in np.linspace(0,1,9)[1:]]
    label='withdraw' if i==z.shape[1]-2 else ('contact' if i==z.shape[1]-3 else 'align')
    piece(pts,label,.73 if i==0 else 1.56)
   seq.extend([seq[-1]]*34);phase.extend(['rest']*34)
   return np.array(seq),np.array(phase)
  except ValueError as ex:
   if str(ex)!='IK':raise
 raise ValueError('no feasible bimanual IK')

"""One proposal for every scene. No case ID, camera ID, ROI or category in the optimizer."""
from common import *
def policy(i,issues):
 keys='blur ghost reflectance occlusion structure materials'.split()
 need(issues and all(set(v)==set(keys)and all(type(x)is int and x in range(4)for x in v.values())for v in issues),'reason codes')
 b,g,r,o,t,m=[sum(v[k] for v in issues)/(3*len(issues))for k in keys]
 j=i-1
 return dict(pressure=dict(zip(keys,[b,g,r,o,t,m])),min_views=1+int(j>0 and g>.38),cell=.004/(1+.21*j*b),budget=190000+int(j*(45000*b+48000*o)),snap=.12+.15*j*t,scale=1.13+j*(.14*o-.18*b-.09*g),trim=.235-.037*j*g,reg=.001/(1+j*(r+m)),steps=145+int(j*(44+54*m+34*r)),edge=.28+.33*j*b,mix=.58+.105*j*o,floor=.36+.091*j*g,spread=2.05+.58*j*o)
def select(rows,previous):
 costs={k:v['objective']for k,v in rows.items()}
 safe=all(v['safe'] for v in rows.values())
 wins=not previous or (sum(costs.values())<sum(previous.values()) and all(v<=previous[k]*1.03 for k,v in costs.items()))
 return bool(wins and safe)

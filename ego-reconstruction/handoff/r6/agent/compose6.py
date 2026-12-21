"""Build two poses of one coherent metric asset hierarchy and calibrated cameras."""
from bottles import *
import sys
stage=sys.argv[1];fine=stage!='initial'
dst=D/stage;dst.mkdir(exist_ok=True)
plan=read(E/'refined.json') if fine else seed()
fit=read(E/'fit.json');h,r=(fit['height'],fit['radius']) if fine else (.122,.034)
edit=read(P/'review.json') if fine else {}
if stage in ('final','detail'):
 step=read(P/'review2.json')
 if stage=='detail':
  notes=read(P/'review3.json');step['emission'].update(notes['emission']);step['inspection']=notes['inspection']
 for field in ['emission','colors','roughness']:edit[field].update(step[field])
 edit.update({k:v for k,v in step.items() if k not in ['emission','colors','roughness']})
if fine:
 for phase,entries in edit.get('poses',{}).items():
  for k,v in entries.items():plan[phase][k]=v
views={}
for i in cal['dev']+cal['reserved']+[0,1043,104,714]:
 for s in ('left','right'):
  K,Q,t=camera(i,s);_,b=initgeom();T=np.eye(4);T[:3,3]=local(t);T[:3,:3]=b.T@Q
  views[f'{s}_{i}']=dict(T=T,K=K,pose='start' if i<500 else 'end')
colors=dict(tile='979eaa',wall='9b9c94',grout='626872',stone='9a9fa2',base='7b8189',board='c8a16e',iron='777970',rim='b0b6b9',switch='8f897b',edge='aaaaa4',deep='181a1f',glass='c8e2ff',red='af2229',cap='dbdee7',neck='48332b',white='e4e2da',ink='565971',wine='531519',cabinet='bfc0b5')
colors.update(edit.get('colors',{}))
rough=dict(tile=.32,stone=.41,wall=.44,iron=.42,glass=.17,red=.37,neck=.26,cap=.48,board=.59)
rough.update(edit.get('roughness',{}))
elements=[]
def box(n,p,whd,c,bevel=.001,col=False,skin='',rot=[0,0,0]):
 elements.append(dict(name=n,pos=p,size=whd,color=c,bevel=bevel,collide=col,skin=skin if fine else '',rot=rot))
def cub(n,x0,x1,y0,y1,z0,z1,c,*args):
 box(n,[(x0+x1)/2,(y0+y1)/2,(z0+z1)/2],[x1-x0,y1-y0,z1-z0],c,*args)
def panel(n,x,y,z,side=False):
 def localbox(part,a,b,c,l,d,h,paint,bevel,ang=0):
  if side:box(n+part,[x+b,y-a,z+c],[d,l,h],paint,bevel,False,'',[ang,0,0])
  else:box(n+part,[x+a,y+b,z+c],[l,d,h],paint,bevel,False,'',[0,ang,0])
 localbox('_plate',0,-.006,0,.085,.011,.085,'switch',.003)
 for j,(a,c,w,l,angle) in enumerate([(-.009,.015,.0047,.009,-.28),(.009,.015,.0047,.009,.28),(0,-.009,.0028,.009,0),(-.01,-.02,.0026,.008,-.59),(.01,-.02,.0026,.008,.59)]):
  localbox('_contact'+str(j),a,-.01175,c,w,.00065,l,'deep',.0003,angle)
X=edit.get('corner_x',1.58);Y=edit.get('rear_y',.002);height=edit.get('joint_z',.37)
cub('worktop',-.89,X,-.596,Y,-.034,0,'stone',.0021,True,'stone')
cub('return_top',.977,X,-1.51,-.596,-.034,0,'stone',.00028 if stage in ('final','detail') else .0018,True,'return')
cub('lower_case',-.88,X-.015,-.572,-.03,-.88,-.035,'base',.001,True)
cub('return_case',1.008,X-.02,-1.49,-.571,-.88,-.035,'base',.001,True)
cub('floor',-2,2,-2,1,-.919,-.89,'base',0,True)
cub('rear_wall',-.90,X+.024,Y,Y+.03,-.03,1.85,'tile',0,True,'tile')
cub('side_wall',X,X+.03,-1.51,Y,-.07,1.85,'wall',0,True,'side')
for j,x in enumerate([.004,.81]):
 cub('vertical_grout_'+str(j),x-.00085,x+.00085,Y-.0006,Y,.001,1.1,'grout')
for j,z in enumerate([height,height+.40]):
 cub('horizontal_grout_'+str(j),-.89,X,Y-.0006,Y,z-.0009,z+.0009,'grout')
 cub('side_grout_'+str(j),X-.0005,X,-1.5,Y,z-.0009,z+.0009,'grout')
cub('splash',-.78,X,-.019,Y,.0001,.030,'rim',.0016,True)
cub('splash_right',X-.019,X,-1.44,-.019,0,.030,'rim',.0016,True)
cub('steel_bar',-.32,.354,-.038,-.019,0,.051,'iron',.0018,True)
for j,x in enumerate([-.093,.213]):box('screw'+str(j),[x,-.0383,.043],[.005,.001,.004],'deep',.00035)
panel('outlet',.703,Y,.298)
box('light_switch',[.791,Y-.0065,.298],[.086,.012,.085],'switch',.0026)
box('rocker',[.791,Y-.013,.298],[.068,.003,.065],'switch',.0015)
panel('side_outlet',X,-.26,.302,True)
tilt=edit.get('board_tilt',-.128);bw=edit.get('board_x',-.143);thick=.020
box('wood',[bw+np.sin(tilt)*.357-thick/2,-.31,.357],[thick,.54,.714],'board',.003,True,'wood',[0,tilt,0])
# The exterior has no reliable depth. Only an observed frame and a translucent proxy.
cub('window_frame',X-.014,X,-1.32,-.521,.224,1.11,'edge',.004)
cub('window_reveal',X-.024,X-.014,-1.297,-.541,.251,1.08,'deep',.002)
cub('window_glass',X-.029,X-.024,-1.285,-.55,.264,1.07,'glass',.001)
cub('window_sill',X-.084,X,-1.324,-.509,.21,.224,'edge',.003)
if fine:
 cub('sash',X-.045,X-.029,-.826,-.799,.24,1.07,'edge',.002)
 cub('rail',X-.045,X-.029,-1.288,-.546,.462,.478,'edge',.002)
if stage in ('final','detail'):
 for ob in elements:
  if ob['name']=='worktop':ob['bevel']=.00032
  if ob['name'].startswith('splash'):ob['bevel']=.0026
  if 'grout' in ob['name']:ob['size'][0 if 'vertical' in ob['name'] else 2]*=1.20
 cub('steel_lip',-.32,.354,-.0395,-.019,.047,.052,'iron',.001)
 cub('plate_gap',.746,.748,Y-.014,Y-.008,.257,.339,'deep')
poses={}
for state,items in plan.items():
 poses[state]={}
 for k,v in items.items():
  R=axes(v)
  if state=='end' and fine and k in names[6:]:R=R@np.diag([-1.,-1.,1.])
  poses[state][k]=dict(xyz=pos(v,r)+[0,0,.00055],R=R,lying=bool(v[3]),axis_rad=v[2])
lathe=profile(h,r,fine)
if stage in ('final','detail'):
 lathe=np.insert(lathe,16,np.array([[.0965,.485],[.0967,.515],[.0974,.515],[.0977,.486]])*[h/.123,r],axis=0)
 lathe=lathe[np.argsort(lathe[:,0])]
save(dst/'spec.json',dict(stage=stage,colors=colors,rough=rough,room=elements,views=views,profile=lathe,height=h,radius=r,poses=poses,edit=edit))

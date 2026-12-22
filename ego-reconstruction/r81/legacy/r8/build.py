from fit import *
import itertools
def support_layout(r):
 # Equilibrium initialization by constrained gravity, local non-overlap and wall clearance.
 guess=np.array([[-.036,-.014,.097],[.046,.006,.246],[.046,.076,.14],[-.081,.045,.221],[.035,.038,.416],[-.034,-.074,.4]])
 def margin(v):
  x=v.reshape(-1,3);a=x[:,2];R=.116+.116*np.minimum(a,.391)
  return np.r_[R-r*1.007-np.linalg.norm(x[:,:2],axis=1),a-r-.008,[np.linalg.norm(x[i]-x[j])-r[i]-r[j]-.0001 for i,j in itertools.combinations(range(6),2)]]
 opt=minimize(lambda v:10*(v.reshape(-1,3)[:,2]@r**2)+.10*np.sum((v.reshape(-1,3)-guess)**2),guess.ravel(),constraints=[dict(type='ineq',fun=margin)],method='SLSQP',options=dict(ftol=1e-11,maxiter=800))
 if not opt.success:print('packing issue',opt.message)
 print('pair/wall minimum',min(margin(opt.x)))
 return opt.x.reshape(-1,3)
def build(k,stage):
 polish=stage not in ['initial','mapped'];fine=stage!='initial';q=read(E/f'{k}_cal.json');F=read(E/'fits.json')[k];out=A/'results'/k/stage;out.mkdir(exist_ok=True,parents=True)
 shapes=[];collision=[];bodies={};poses={'start':{},'end':{}};views={}
 def pose(x,R=0.):return dict(xyz=x,R=rot(R) if np.ndim(R)==0 else R)
 def obj(name,root,kind,p,size,col,tex='',rough=.64,b=.001,R=0.,**kw):
  shapes.append(dict(name=name,root=root,kind=kind,size=size,color=col,skin=tex if fine else '',rough=rough,bevel=b if fine else 0,**pose(p,R),**kw))
 def hit(root,kind,p,size,R=0.):
  collision.append(dict(root=root,kind=kind,size=size,**pose(p,R)))
 def room(name,p,size,col,tex='',rough=.68,b=.002,R=0.,coll=False,**kw):
  obj(name,'Room','box',p,size,col,tex,rough,b,R,**kw)
  if coll:hit('Room','box',p,size,R)
 def dyn(name,mass,dim,start,end,com=[0,0,0]):
  bodies[name]=dict(mass=mass,dim=dim,com=com)
  poses['start'][name]=start;poses['end'][name]=end
 for state,frames in [('start',[0,3,6]),('end',[q['N']-1,q['N']-4,q['N']-7])]:
  for ix,i in enumerate(frames):
   for eye in ['left','right']:
    K,R,t=cam(q,i,eye);o,B=axes(k);T=np.eye(4);T[:3,:3]=B.T@R;T[:3,3]=B.T@(t-o)
    views[f'{state}_{ix}_{eye}']=dict(K=K,T=T,pose=state,index=i,eye=eye)
 if k=='books':
  room('TileFloor',[0,0,-.022],[3.1,3.6,.044],'7f806c','tiles',.37,coll=True)
  room('Plaster',[.441,-.18,1.185],[.055,4.1,2.37],'828389','plaster',.86,coll=True,face='-x')
  room('SideWall',[-.55,-1.145,1.15],[2.05,.05,2.3],'8b8c92','back',.77,coll=True,face='+y')
  room('Skirting',[.407,-.18,.036],[.014,4.1,.072],'676661')
  room('WallMark',[.412,.465,.484],[.002,.041,.002],'444548',R=0)
  x,y,r,_=F['rim'];z=.455
  obj('MarbleTop','Room','cylinder',[x,y,z-.011],[r,.022],'aaabb0','marble',.41,.003)
  hit('Room','cylinder',[x,y,z-.011],[r,.022]);obj('MarbleEdge','Room','cylinder',[x,y,z-.024],[r-.004,.005],'8c8478',b=.001)
  for j in range(4):
   a=pi/2*j+pi/4;p=[x+.258*cos(a),y+.258*sin(a),.215];obj('Post'+str(j),'Room','cylinder',p,[.018,.43],'756954');hit('Room','cylinder',p,[.018,.43])
  room('WindowRecess',[.392,.820,1.05],[.12,.233,2.1],'464443',coll=True)
  for j in range(7):room('Drape%d'%j,[.337+.014*sin(j*1.82),.735+.029*j,1.03],[.085,.039,2.01],'353338',b=.012)
  obj('Seat','Room','cylinder',[-.648,.401,.26],[.176,.041],'a4a592',b=.012)
  obj('Swivel','Room','cylinder',[-.648,.401,.123],[.021,.246],'8c8c8a',metal=.6)
  for a in range(5):
   v=a*pi*.4;u=[cos(v),sin(v)];room('ChairLeg'+str(a),[-.648+.123*u[0],.401+.123*u[1],.047],[.261,.032,.017],'8f9091',R=v,b=.006,metal=.85)
   obj('Caster'+str(a),'Room','cylinder',[-.648+.236*u[0],.401+.236*u[1],.022],[.024,.044],'212222')
  room('RackBacking',[0,-1.104,.897],[.59,.015,1.79],'929396','shelfBack',face='+y',coll=True)
  for i,h in enumerate([.042,.321,.625,.979,1.296,1.61]):
   room('Shelf%d'%i,[-.004,-.948,h-.01],[.57,.296,.020],'998a70','oak',b=.0015,coll=True,face='all')
  for x,j in [(-.293,'R'),(.286,'L')]:
   for y,h in [(-1.086,'Back'),(-.811,'Face')]:
    room('Frame'+j+h,[x,y,.807],[.017,.017,1.614],'a7a8a5',coll=True)
   for n,z0 in enumerate([.035,.31,.614,.968,1.286,1.6]):
    room(f'Rail{j}{n}',[x,-.947,z0],[.015,.284,.016],'aaa9a7')
  for j,(x,z0,col) in enumerate([(.13,.321,'b6b32d'),(-.058,.321,'343453'),(-.031,.979,'354679'),(.004,1.016,'835555'),(.066,.042,'a49067')]):
   room('ExtraPages%d'%j,[x,-.915,z0+.014],[.158,.239,.028],'bbb9aa')
   room('ExtraCover%d'%j,[x,-.915,z0+.029],[.161,.241,.002],col)
   room('ExtraSpine%d'%j,[x,-.794,z0+.015],[.161,.003,.03],col)
  if polish:
   room('ShelfBox',[.092,-.904,.183],[.31,.23,.138],'595639',b=.006)
   room('Label',[.135,-.792,.334],[.143,.024,.007],'caca65')
   room('LooseBook',[-.066,-.804,.359],[.166,.189,.018],'9396b8')
   room('LowerFile',[.243,-.84,.067],[.058,.104,.048],'5e3421')
   room('WindowLining',[.32,.846,1.05],[.093,.260,2.1],'352e2a')
   room('TableApron',[.003,.183,.392],[.31,.108,.077],'766255')
  # Covers lie in XY. Spines along Y. Top faces of shelf books point towards +Y.
  data=[('Literature',.175,.247,.014,-.197,.216,-.54,.265,'803428'),('Maths',.189,.256,.012,.002,.066,-.749,.314,'293341'),('Moral',.207,.264,.014,-.167,-.124,-.758,.32,'b9361c'),('Physics',.190,.264,.012,.038,-.260,-1.860,.293,'ac4458'),('Chinese',.185,.252,.011,.027,-.114,-2.196,.252,'d0c39d')]
  ys=-1.094
  if polish:
   centers=[(-.197,.216),(.00482,.06899),(-.17829,-.11896),(.04647,-.26802),(.022,-.114)]
   data=[(n,w,h,.014,*centers[j],a,m,c)for j,(n,w,h,d,cx,cy,a,m,c) in enumerate(data)]
  for j in [3,2,1,4,0]:
   name,w,h,d,cx,cy,a,m,col=data[j];yy=ys+d/2;ys+=d+.0006
   p=[cx,cy,z+d/2+(([0,0,0,0,.01415] if polish else [0,.0143,0,0,.027])[j])]
   rr=np.array([[-1,0,0],[0,0,1],[0,1,0.]])
   dyn(name,m,[w,h,d],pose(p,a),pose([-.046+.001*j,yy,.625+h/2],rr))
   hit(name,'box',[0,0,0],[w-.0003,h-.0003,d])
   obj(name+'Leaves',name,'box',[.0005,0,0],[w-.003,h-.002,d-.0012],'ddd7c5','pages',.77,.00055,face='edge')
   obj(name+'Front',name,'box',[0,0,d/2-.00035],[w,h,.0007],col,name,.45,.00018)
   obj(name+'Back',name,'box',[0,0,-d/2+.00035],[w,h,.0007],col,b=.00015)
   obj(name+'Spine',name,'box',[-w/2+.0009,0,0],[.0018,h,d],col,b=.0008)
  lights=[([-.50,-.04,1.82],1.42,23,[.94,.97,1]),([-.68,-.67,1.1],.88,5,[1,.92,.81])]
 else:
  room('GlossPorcelain',[0,0,-.025],[3.6,3.6,.05],'b9b6a5','porcelain',.26,b=.0005,coll=True)
  for x in [-1.145,-.384,.377,1.138]:room('SeamX'+str(round(x*100+200)),[x,0,.00004],[.0018,3.59,.00008],'847966',b=0)
  for y in [-1.064,-.305,.456]:room('SeamY'+str(round(y*100+200)),[0,y,.00004],[3.59,.0018,.00008],'847966',b=0)
  room('Wallpaper',[.486,0,1.2],[.045,3.4,2.4],'96968d','paper',.78,coll=True,face='-x')
  room('Trim',[.457,0,.037],[.013,3.4,.074],'bbc0bc',b=.002,coll=True)
  room('TrimBead',[.454,0,.0765],[.011,3.4,.005],'d1d3cc')
  room('Corner',[.457,.398,1.2],[.032,.042,2.4],'656460')
  room('Window',[-.68,.523,1.20],[2.4,.04,2.4],'171a21',coll=True)
  obj('Pleats','Room','curtain',[0,0,0],[1.2,2.28],'494e59','pleats',.86,0)
  obj('WarmEdge','Room','curtain',[-1.21,0,0],[.58,2.20],'886b62',b=0)
  r,h,cx,cy,tx,ty=F['rim'];rb=.121
  dyn('Basket',.56,[2*r,2*r,h],pose([cx,cy,0],-.22 if polish else -.61 if fine else -.42),pose([tx,ty,0],-.87 if fine else -.74),[0,0,.163])
  obj('SlottedShell','Basket','basket',[0,0,0],[rb,r,h],'6a6e77' if polish else '626469',rough=.48,b=.0006)
  obj('BottomDisk','Basket','cylinder',[0,0,.003],[rb,.006],'66676e',b=.002)
  obj('TopRoll','Basket','torus',[0,0,h],[r-.0008,.00165],'aaaab1',b=0)
  hit('Basket','cylinder',[0,0,.003],[rb,.006])
  for j in range(24):
   ang=2*pi*j/24;R=rot(ang)@Rotation.from_euler('y',np.arctan((r-rb)/h)).as_matrix()
   hit('Basket','box',[(r+rb-.004)/2*cos(ang),(r+rb-.004)/2*sin(ang),h/2+.003],[.004,2*r*np.tan(pi/24),np.hypot(h,r-rb)-.002],R)
  for j in range(2):
   a=pi*j-.40;r0=r-.003
   p=[r0*cos(a),r0*sin(a),h*.719]
   obj('Leather'+str(j),'Basket','box',p,[.009,.034,.096],'754221',b=.004,R=rot(a)@Rotation.from_euler('y',.11).as_matrix())
   obj('Rivet'+str(j),'Basket','cylinder',[(r0+.007)*cos(a),(r0+.007)*sin(a),p[2]+.032],[.008,.005],'bfa66e',metal=.76,R=rot(a)@Rotation.from_euler('y',pi/2).as_matrix())
  labels=['Melon','Football','Orbit','Circus','Lime','Numbers']
  radii=np.array([.085,.090,.064,.056,.095,.076]);pts=np.array(F['balls']);pts[5,:2]=[.011,.300]
  if polish:
   pack=read(E/'packing.json');radii=np.array(pack['radii']);packed=np.array(pack['positions'])
  else:packed=support_layout(radii)
  print('packed',packed.round(4))
  for j,name in enumerate(labels):
   x,y=pts[j,:2];r=radii[j];p=[x,y,r];pe=rot(1.16 if stage=="mapped" else 0.)@packed[j]+[tx,ty,0]
   dyn(name,[.103,.12,.068,.063,.123,.078][j],[2*r]*3,pose(p),pose(pe))
   hit(name,'sphere',[0,0,0],[r])
   obj(name+'Body',name,'sphere',[0,0,0],[r],['258b33','ce428a','cd4114','b24226','7faf23','182a9b'][j],name,.33,0)
  lights=[([-.75,.24,1.85],.104,35,[1,.978,.918]),([.22,-.42,1.44],.09,10,[.95,.98,1])] if polish else [([-.405,-.425,1.67],.21,35,[1,.972,.909]),([.034,-.48,1.36],.20,12,[.95,.98,1])]
 if stage in ['studio','release']:
  for name,p in read(E/(k+'_settle.json')).items():
   poses['end'][name]['xyz']=p
 if stage=='release':
  if k=='books':
   for v in shapes:
    if v['name']=='LooseBook':v['xyz']=[-.066,-.875,.359]
    if v['name']=='ExtraSpine1':v['color']='272644'
    if v['name']=='FrameLFace':v['color']='8d9698'
    if v['name']=='WindowLining':v['xyz']=[.28,.84,1.05]
    if v['name'].startswith('ExtraCover'):v['color']={'ExtraCover0':'aca747','ExtraCover1':'2c2a42'}.get(v['name'],v['color'])
   room('FileSticker',[.135,-.833,.3535],[.11,.055,.001],'bfc0a7')
   room('TagOnLip',[.075,-.812,.3538],[.023,.043,.0014],'d3cfc4')
   room('SmallBlueBox',[-.14,-.889,.998],[.111,.129,.038],'335176',b=.003)
   for j in range(6):room('LabelRule'+str(j),[.074,-.825+j*.004,.3547],[.014,.002,.0004],'727179',b=0)
  else:
   poses['start']['Numbers']['R']=Rotation.from_euler('x',-1.94).as_matrix()
   lights=[([-.95,.86,1.74],.075,28,[1,.978,.918]),([.58,-.76,1.69],.065,5,[.95,.98,1])]
   for v in shapes:
    if v['name']=='SlottedShell':v['color']='575a62'
    if v['name']=='BottomDisk':v['color']='61667b'
    if v['name']=='GlossPorcelain':v['rough']=.17
 save(out/'spec.json',dict(case=k,stage=stage,shapes=shapes,collision=collision,bodies=bodies,poses=poses,views=views,lights=lights,axes=axes(k)))
if __name__=='__main__':
 for k in ['books','toys']:build(k,sys.argv[1])

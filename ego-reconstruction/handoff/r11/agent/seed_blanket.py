from constraints import *
groups=apply_context('blanket')
assert {'boundary','detail','atlas','linen'}<=groups
stage=sys.argv[1];fine=stage!='first'
p=scene('blanket',stage,[.682,-1.02,-.91],R(-2.736))
p.update(ambient=[.14,.15,.19],fill=.54 if fine else .48)
# Rigid per-endpoint registration to the mattress surface, derived from training views only.
off={0:[0,0,-.032],367:[-.013,.018,.049]}
for v in p['views'].values():v['T'][:3,3]+=off[0 if v['pose']=='start' else 367]
noise('Wood','85806f',[(13,9,9),(56,4,3),(566,28,.5)],1024,640)
add('Oak',[0,0,-.018],[6,5,.036],'a1957e','Wood',.45,coll=True)
for j in range(24):add('Join'+str(j),[-2.64+j*.22,0,0],[.001,4,.0001],'796f5f',b=0)
add('NorthWall',[0,1.128,1.45],[6,.08,2.9],'80808a',coll=True)
add('EastWall',[2.685,-.75,1.45],[.08,3.78,2.9],'84858c',coll=True)
add('FootTrim',[0,1.067,.034],[5.32,.042,.068],'312825')
add('SideTrim',[2.638,-.75,.051],[.021,3.77,.102],'312825')
add('Frame',[-.008,1.038,.48],[1.624,.102,.96],'2d303e',b=.018,coll=True)
add('Upholstery',[-.008,.987,.674],[1.469,.038,.565],'474a56',b=.015)
add('Bed',[-.008,.025,.165],[1.554,1.915,.33],'58453e',b=.018,coll=True)
# Registered surface atlas. Source gating protects the bed texture from hands and the blanket.
W,H=1112,1360
U,V=np.meshgrid((np.arange(W)+.5)/W,1-(np.arange(H)+.5)/H)
X=np.stack([U*1.584-.80,V*1.93-.94,U*0+.48],axis=2)
def sample(i,poly):
 src=img('blanket',read(E/'blanket_cal.json'),i)
 m=project(i,X-off.get(i,[0,0,-.017])).astype('f')*2
 mask=np.ones(src.shape[:2],'uint8')
 cv2.fillPoly(mask,[np.int32(poly)*2],0)
 ok=cv2.remap(mask,m,None,cv2.INTER_NEAREST).astype(bool)
 return cv2.remap(src,m,None,cv2.INTER_LINEAR),ok
atlas=np.zeros((H,W,3),'f');support=np.zeros((H,W),'f');owner=np.full((H,W),-1)
for i,poly in [(184,[[64,728],[342,403],[369,0],[606,0],[659,420],[875,728]]),(306,[[0,728],[296,349],[699,290],[935,728]]),(0,[[30,728],[199,465],[270,90],[611,115],[721,495],[910,728],[705,728],[619,571],[278,625],[178,728]]),(367,[[320,728],[390,468],[716,512],[816,728]])]:
 if not fine and i==306:continue
 x,m=sample(i,poly)
 # Keep a continuous source on each large region. Avoid joining unrelated motifs at the image boundary.
 if i==367:m&=(X[:,:,1]<.972)&(X[:,:,1]>-.925)
 if i==0:m&=(X[:,:,0]<.775)&(X[:,:,1]<.945)
 dist=cv2.distanceTransform(m.astype('uint8'),cv2.DIST_L2,5)
 w=np.clip(dist/66,0,1);w=w*w*(3-2*w)
 w[(support==0)&m]=1
 w[(i==367)&(X[:,:,0]<-.44)]*=np.clip((X[:,:,0][(i==367)&(X[:,:,0]<-.44)]+.73)/.29,0,1)
 w[(support==0)&m]=1
 atlas=atlas*(1-w[:,:,None])+x*w[:,:,None];support[m]=1;owner[w>.5]=i
h=support==0
for i in [556,-556,360,-360]:
 a=np.roll(owner,i,axis=1)>=0;use=h&a;atlas[use]=np.roll(atlas,i,axis=1)[use];h[use]=False
atlas[h]=[159,129,105]
# Blend out discontinuities in the unobserved zones only.
w0=cv2.GaussianBlur(np.float32((owner<0)|((X[:,:,1]<-.70)&(owner!=367))),(0,0),9)
atlas=np.uint8(atlas*(1-.78*w0[:,:,None])+cv2.GaussianBlur(atlas,(0,0),10)*(.78*w0[:,:,None]))
texture('Floral',atlas);texture('AtlasSupport',np.uint8((owner>=0)*255))
p['atlas_fraction']=float(np.mean(owner>=0))
add('Mattress',[-.008,.025,.40],[1.584,1.93,.16],'71879e','Floral',.95,.042,face='+z',coll=True)
# A chair with stacked linens and a long bolster
for j in range(4):add('ChairLeg'+str(j),[.92+j%2*.45,.267+j//2*.42,.19],[.018,.38],'241e1f',kind='cylinder')
add('Seat',[1.17,.48,.353],[.544,.513,.051],'532f34',b=.022,coll=True)
add('Backrest',[1.17,.756,.526],[.55,.044,.47],'49312f',b=.016)
for j,shade in enumerate(["b75d53","4baf43","7a83ad","817757"]):noise("Knit"+str(j),shade,[(7,4,14),(43,5,9),(180,128,8)],192,128)
for j,col in enumerate(['9c5146','548b42','7289b0','797052']):
 add('Linen'+str(j),[1.163+.042*sin(j*5),.464,.42+.078*j],[.537-j*.02,.471,.087],col,b=.037,a=R(.13+.135*j)@R(.043*(-1)**j,'x'),tex=('Floral' if j==2 else 'Knit'+str(j)),face='all')
add('Bolster',[1.134,.414,.734],[.819,.234,.202],'66534a',b=.096,a=R(.23)@R(-.17,'y'))
add('Ochre',[1.146,.442,.835],[.332,.137,.112],'a57830',b=.052,a=.24)
# fabric folds, label, tray, peripheral loop and round step
add('Tag',[.813,.205,.699],[.038,.006,.017],'c8c3b8',a=.09)
warp('Printed',367,[[537,239],[624,232],[618,255],[531,259]],165,73)
warp('Spring',367,[[590,223],[629,187],[632,229],[550,232]],172,78)
# Continuous draped borders with perspective-correct face UVs instead of repeated stripes.
for idx in range(2):
 Vd=[];Fd=[];T=[]
 for y in range(6):
  for j in range(33):
   a=j/32;f=y/5
   Vd.append([.918+.467*a+.015*idx,.134+.044*a+.011*sin(19*a+idx)+.012*sin(8*a+f)-.033*idx+.014*f,.345+.032*a+.105*idx+.129*f+.013*cos(13*a+idx)+.013*sin(5*a)*f])
   T.append([a,f])
   if y*j>0:
    h0=33*y+j;Fd.extend([[h0-34,h0-33,h0],[h0-34,h0,h0-1]])
 add('DrapedHem'+str(idx),[0,0,0],[.48,.124],'768970',['Printed','Spring'][idx],.84,0,kind='sheet',V=Vd,V2=Vd,F=Fd,UV=T,thick=.005,fill=.45)
add('DarkRail',[.904,.198,.488],[.019,.020,.289],'241d1c',b=.01)
add('Cup',[2.02,.811,.186],[.157,.372],'9ea0a2',kind='cylinder',b=.016)
add('Lip',[2.02,.811,.37],[.159,.033],'b3b4b3',kind='torus',b=0)
add('Opening',[2.02,.811,.384],[.126,.008],'595059',kind='cylinder')
add('Inset',[2.031,.772,.393],[.064,.018],'746931',kind='cylinder')
add('StoolSeat',[2.249,-.024,.287],[.147,.044],'8a9097',b=.012,kind='cylinder',coll=True)
add('Slot',[2.249,-.024,.309],[.021,.004],'656967',kind='cylinder')
for j in range(4):
 rot=R(.384+pi*j/2)
 add('StoolFoot'+str(j),np.array([2.249,-.024,.139])+rot@[.125,0,0],[.063,.083,.285],'888d92',b=.019,a=rot@R(-.137,'y'))
 add('Arch'+str(j),np.array([2.249,-.024,.216])+rot@[.115,0,0],[.06,.130,.110],'888d92',b=.024,a=rot)
add('StoolFootRing',[2.249,-.024,.046],[.136,.023],'7e8389',kind='torus')
# Partially observed peripheral features. Reconstruct only the sectors visible in the old stereo evidence.
from scipy.interpolate import CubicSpline
def line_on_floor(tag,points,width,col):
 steps=np.arange(len(points));path=CubicSpline(steps,np.array(points),bc_type='natural')(np.linspace(0,steps[-1],4*len(points)))
 pts=[intersect('22L',*xy,width) for xy in path]
 cord(tag,pts,width,col,rough=.66,fill=.7)
line_on_floor('Loop',[(893,740),(867,684),(851,632),(815,592),(805,614),(827,643),(840,592),(847,575),(889,602),(927,652),(967,665)],.0036,'eee6d8')
line_on_floor('LoopCurve',[(852,630),(866,607),(890,613),(935,666)],.003,'eae1d8')
line_on_floor('ArchBlack',[(993,490),(954,482),(911,485),(893,509),(905,559),(946,606),(997,639)],.020,'12121a')
line_on_floor('ArchInner',[(913,557),(953,552),(976,534)],.018,'16171e')
line_on_floor('ArchStem',[(927,484),(957,511),(986,558)],.018,'14151d')
pa=intersect('22L',936,640,.013);pb=intersect('22L',891,608,.013)
def slab(tag,a,b,w,h,c):
 theta=np.arctan2(*(b-a)[:2][::-1]);add(tag,(a+b)/2,[np.linalg.norm(b-a),w,h],c,a=theta,b=.008)
slab('Strip',pa,pb,.046,.025,'ccd3d5')
slab('Dashes',pa+[0,0,.013],(pa+pb)*.5+[0,0,.013],.017,.002,'232232')
for j in range(16):add('Drape'+str(j),[2.50+.038*sin(j*2.5),-.728+.054*j,1.69],[.13,.077,1.987+.048*sin(j)],'353947',b=.031)
# Continuous shell with the same vertex IDs in both states. A width fold and four alternating longitudinal runs.
nx,ny=52,88
u,v=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1));u=u.ravel();v=v.ravel()
U0=u-.5;V0=v-.5
x=.006+.81*U0-.091*V0+.012*np.sin(9*v+3*u)
y=-.214+1.117*V0+.102*U0+.034*np.sin(5*u+1)
z=.507+.007*np.sin(9*v+3*u)+.006*np.cos(13*u-3*v)+.005*np.sin(24*v+11*u)
if fine:
 z+=.022*np.exp(-((v-.85+.5*u)/.043)**2)+.013*np.exp(-((v-.18-.24*u)/.061)**2)+.01*np.exp(-((v-.086-.13*u)/.022)**2)
 z+=.002*np.sin(69*u+9*v)+.0015*np.sin(97*v+4*u)
z+=.033*np.exp(-((v-.83+.56*u)/.044)**2-((u-.74)/.32)**2)+.021*np.exp(-((v-.62+.35*u)/.043)**2-((u-.69)/.32)**2)
z+=.023*np.exp(-((v-.118-.036*np.sin(7*u))/.033)**2-((u-.267)/.28)**2)+.015*np.exp(-((u-.021)/.017)**2)
z+=.018*np.exp(-((v-.976)/.017)**2)
z+=.018*np.exp(-((v-.794+.556*u)/.020)**2-((u-.728)/.37)**2)
z+=.012*np.exp(-((v-.535+.421*u)/.021)**2-((u-.461)/.32)**2)
z+=.03*np.exp(-((v-.95+.22*u)/.045)**2-(u/.16)**2)
z=np.maximum(.489,z)
x+=.035*u*(1-v)+.012*np.sin(v*11)*(u-.5)
y+=.056*u*np.exp(-(v/.22)**2)
V1=np.c_[x,y,z]
# Centreline bends have a semicircular neutral section, layers keep a small clearance.
def concert(t,length,n,r):
 run=(length-(n-1)*pi*r)/n;s=t*length
 j=np.minimum((s/(run+pi*r)).astype(int),n-1);a=s-j*(run+pi*r);d=(-1.)**j
 phi=np.clip((a-run)/r,0,pi)
 return d*(np.minimum(a,run)-run/2+r*np.sin(phi)),2*r*j+r*(1-np.cos(phi)),d*np.cos(phi),d*np.sin(phi)
xx,h,_,_=concert(u,.83,2,.008)
yy,zz,tz,ty=concert(v,1.15,4,.017)
h-=.008
w=(zz+h*tz+.01)/.128
V2=np.c_[xx*(1.09+.025*np.sin(33*yy))+.009*np.sin(8*v+3*u),yy-h*ty+.008*np.sin(27*xx+4*v),.499+zz+h*tz+.003*np.sin(18*xx+34*yy)+w*(.007*np.cos(xx*24+yy*4)-.022*np.exp(-((np.abs(xx)-.14)/.045)**2-((yy+.082)/.047)**2))]@R(-.634).T+[.282,-.756,0]
F=[]
for j in range(ny):
 for i in range(nx):
  a=j*(nx+1)+i;F.extend([[a,a+1,a+nx+2],[a,a+nx+2,a+nx+1]])
noise('Fleece','a08d69' if fine else 'baa378',[(5,6,5),(76,74,1.6),(512,640,3)],512,640)
# Use the unoccluded fabric interior, feather boundaries, suppress hand zones.
im=img('blanket',read(E/'blanket_cal.json'),0)
xy=project(0,V1-off[0]).astype('f').reshape(ny+1,nx+1,2)*2
samplexy=cv2.resize(xy[::-1],(512,640),interpolation=2)
skin=cv2.remap(im,samplexy,None,cv2.INTER_LINEAR).astype(float)
idx=np.minimum(np.arange(512),np.arange(511,-1,-1))[None,:];idy=np.minimum(np.arange(640),np.arange(639,-1,-1))[:,None]
wt=np.clip(np.minimum(idx,idy)/32,0,1)*np.clip((skin[:,:,0]-82)/18,0,1)
wt*=np.clip((skin[:,:,2]-skin[:,:,0]-18)/13,0,1)*np.clip((599-np.arange(640)[:,None])/34,0,1)
wt*=1-np.clip((np.arange(640)[:,None]-381)/36,0,1)*np.clip((136-idx)/31,0,1)
base=cv2.imread(str(A/'results/blanket'/stage/'textures/Fleece.png')).astype(float)
texture('Fleece',(.12+((1-wt)*.88))[:,:,None]*base+.88*wt[:,:,None]*skin)
body('Throw',[.83,1.15,.012],.47,pose(),role='cloth',grid=[nx,ny])
add('ThrowShell',[0,0,0],[.83,1.15],'ae976e','Fleece',.96,0,base='Throw',fill=.405,kind='sheet',V=V1,V2=V2,F=F,UV=np.c_[u,v],thick=.009)
light([-.42,-.54,2.29],1.12,14,[0,0,.41],[.91,.95,1])
light([1.76,-.27,1.86],.68,6,[.96,.52,.62])
light([-1.32,.81,1.23],.226,6.8,[0,0,.48]) 
p['feedback']=dict(applied=sorted(groups),estimated_bed_width=1.584,trim_occluder_removed=True)

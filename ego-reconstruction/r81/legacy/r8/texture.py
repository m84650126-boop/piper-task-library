from fit import *
import warnings
warnings.filterwarnings('ignore',category=RuntimeWarning)
cv2.setNumThreads(4);rng=np.random.default_rng(330)
def grid(w,h):
 u,v=np.meshgrid((np.arange(w)+.5)/w,1-(np.arange(h)+.5)/h)
 return u,v
def tex(n,a):
 p=D/'textures'/(n+'.png');assert cv2.imwrite(str(p),np.clip(a,0,255).astype('uint8'),[16,3])
@lru_cache(maxsize=16)
def image(k,i):return img(k,read(E/f'{k}_cal.json'),i)
def sample(i,X):
 m=project(local(k,i),X).astype('f')*2
 return cv2.remap(image(k,i),m,None,cv2.INTER_LINEAR)
def skin(name,i,corners,base,seg=None,wh=(420,580),exclude=[]):
 w,h=wh;src=image(k,i);quad=np.float32(corners)*2
 mat=cv2.getPerspectiveTransform(quad,np.float32([[0,0],[w,0],[w,h],[0,h]]))
 a=cv2.warpPerspective(src,mat,(w,h))
 m=np.full(src.shape[:2],255,'uint8')
 if seg is not None:m=cv2.resize(np.uint8(mask(k,i)[seg])*255,src.shape[1::-1],interpolation=0)
 for poly in exclude:cv2.fillPoly(m,[np.int32(poly)*2],0)
 good=cv2.warpPerspective(m,mat,(w,h))>120
 good=cv2.erode(good.astype('uint8'),np.ones((5,5),'uint8')).astype(bool)
 gap=np.uint8(~good)*255
 if seg is not None or exclude:
  sm=cv2.resize(a,(w//3,h//3));g=cv2.resize(gap,sm.shape[1::-1],interpolation=0)
  b=cv2.resize(cv2.inpaint(sm,g,5,cv2.INPAINT_TELEA),(w,h))
  a[~good]=b[~good]
  a[cv2.distanceTransform(gap,1,3)>90]=base
 measured[name]=dict(frame=i,quad960=corners,support=round(float(good.mean()),4))
 tex(name,cv2.addWeighted(a,1.30,cv2.GaussianBlur(a,(0,0),3),-.30,0))
def pattern(w,h,mid,factors):
 a=np.ones((h,w,3))*np.array(mid[::-1])
 for x,y,sd in factors:a+=cv2.resize(rng.normal(0,sd,(y,x)),(w,h),interpolation=2)[:,:,None]
 return a
def books():
 skin('Literature',90,[[217,359],[337,320],[389,474],[249,534]],[39,50,86],0)
 skin('Maths',0,[[298,412],[405,366],[480,508],[339,578]],[49,41,33],1)
 skin('Moral',30,[[368,549],[544,511],[617,725],[407,824]],[30,49,100],1)
 skin('Physics',90,[[687,375],[800,480],[685,607],[554,494]],[65,45,77],1)
 skin('Chinese',30,[[383,337],[519,319],[562,506],[406,538]],[117,144,152],0,exclude=[[[390,418],[428,436],[413,527],[375,468]],[[528,397],[577,386],[581,511],[527,514],[514,438]]])
 # Repair only unobserved portions below the printed heading, using a gradient estimated from clean book-edge pixels.
 p=D/'textures/Maths.png';a=cv2.imread(str(p));u,v=grid(420,580)
 w=np.clip((.75-v)*20,0,1)
 paper=pattern(420,580,[48,52,64],[(6,8,4),(411,570,1.2)])
 paper+=np.clip((v-.34)*90,0,22)[:,:,None]
 a=a*(1-w[:,:,None])+paper*w[:,:,None]
 tex('Maths',a)
 if sys.argv[1]=='release':
  # Keep the two verified header lines while removing the occluding hand boundary.
  b=cv2.warpPerspective(image('books',0),cv2.getPerspectiveTransform(np.float32([[298,412],[405,366],[480,508],[339,578]])*2,np.float32([[0,0],[420,0],[420,580],[0,580]])),(420,580))
  w=np.clip((v-.637)*29,0,1)*np.clip((.81-u+(v-.68)*1.75)*22,0,1)
  a=(1-w[:,:,None])*a+w[:,:,None]*b
  tex('Maths',a)
 t=pattern(384,128,[176,173,161],[(4,128,10),(16,18,4)])
 tex('pages',t)
 u,v=grid(1000,1000);x,y,r,_=F['rim']
 X=np.stack([x+(u-.5)*2*r,y+(v-.5)*2*r,u*0+.455],-1)
 # Consensus at fixed world coordinates. Reject foreground by chroma and local support.
 stack=[]
 for i in [0,30,60,90,150,180,210,240,270,300]:
  a=sample(i,X).astype('f');mu=a.mean(2);ch=np.ptp(a,2)
  good=(mu>95)&(mu<169)&(ch<17)
  good=cv2.erode(np.uint8(good),np.ones((9,9),'uint8'))>0
  a[~good]=np.nan;stack.append(a)
 t=np.nanmedian(np.stack(stack),axis=0);valid=np.isfinite(t[:,:,0])
 base=pattern(1000,1000,[132,133,135],[(7,14,2.4),(440,280,1.)])
 for i in range(3):
  b=np.where(valid,t[:,:,i],base[:,:,i])
  t[:,:,i]=cv2.GaussianBlur(b,(7,7),1.4)
 measured['marble']=float(valid[(u-.5)**2+(v-.5)**2<=.25].mean());tex('marble',t*.99 if sys.argv[1]!='release' else .64*t+.36*cv2.GaussianBlur(t.astype('f'),(0,0),11))
 for n,mid in [('plaster',[115,120,124]),('back',[117,122,130]),('shelfBack',[137,143,154])]:
  a=pattern(1024,768,mid,[(5,4,3.8),(17,13,1.1),(520,500,.9)])
  if n=='plaster':
   u,v=grid(1024,768);X=np.stack([u*0+.414,(u-.5)*4.1-.18,v*2.37],-1);b=sample(0,X)
   good=(b.mean(2)>84)&(b.mean(2)<156)&(np.ptp(b,axis=2)<21)&(v>.208)
   weight=cv2.GaussianBlur(good.astype('f'),(0,0),14);ab=cv2.GaussianBlur(b.astype('f')*good[:,:,None],(0,0),14);a=a*(1-weight[:,:,None])+ab
   a+=rng.normal(0,.95,(*u.shape,1))
  tex(n,a)
 # A full patch of the repeated tile motif observed to the left of the table.
 u,v=grid(1152,1296);x=(u-.5)*3.1;y=(v-.5)*3.6
 a=pattern(1152,1296,[105,101,77],[(42,38,4.3),(285,331,1.6)])
 X=np.stack([x,y,x*0],2)
 # Repeated floor geometry, projection of an unobstructed region in frame 180.
 U=(x+.018)%.296-.148;V=(y+.025)%.296-.148
 g=(abs(U)>.145)|(abs(V)>.145);a[g]*=.60
 for j in [-1,1]:
  for l in [-1,1]:
   rad=np.hypot(U+j*.148,V+l*.148)
   a[(abs(rad-.136)<.0019)|(abs(rad-.126)<.001)]*=.73
   a[(abs(rad-.109)<.0017)&(abs(abs(U)-abs(V))<.063)]*=.80
 a[abs(np.hypot(U,V)-.116)<.0017]*=.73
 tex('tiles',a*.85)
 t=pattern(896,448,[122,114,98],[(8,108,3.4),(56,448,1.8),(6,16,3.),(175,270,1.25)])
 # Grain along long side, warped by a low-frequency wave
 u,v=grid(896,448);tex('oak',cv2.remap(t,(u*895).astype('f'),(v*447+3*np.sin(9*u+v*20)).astype('f'),1,borderMode=2))
def toys():
 tex('paper',pattern(640,768,[120,121,115],[(11,14,2),(190,200,1.3),(640,768,1)]))
 tex('porcelain',pattern(960,960,[144,145,133],[(15,12,2.4),(160,130,1.2)]))
 tex('pleats',pattern(620,850,[63,69,78],[(8,5,3.8),(35,20,1.5),(580,800,2)]))
 u,v=grid(768,384);a=(u-.5)*2*pi;b=(v-.5)*pi
 V=np.stack([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)],-1)
 for j,name in enumerate(['Melon','Football','Orbit','Circus','Lime','Numbers']):
  state='end' if name=='Numbers' else 'start';i=478 if state=='end' else 0;pp=spec['poses'][state][name]
  center=np.array(pp['xyz']);r=spec['bodies'][name]['dim'][0]/2
  M=local(k,i);tc=-np.linalg.inv(M[:,:3])@M[:,3];facing=unit(tc-center);R=np.array(pp['R'])
  pts=r*V@R.T+center
  uv=project(M,pts)
  xy=np.array([[426,464],[556,253],[728,238],[631,302],[769,334],[519,319]])[j]
  xy0=project(M,center)
  uv+=(xy-xy0)*.87
  colors=[[34,119,53],[167,51,109],[143,50,33],[184,63,38],[101,152,32],[28,35,150]]
  z=np.ones_like(V)*colors[j][::-1]
  if j==0:
   stripe=np.sin(np.arctan2(V[:,:,0],V[:,:,2])*8+.22*np.sin(46*V[:,:,1])+.28*np.cos(a*9))>.46
   z[stripe]=[23,29,15]
  elif j==1:
   for c in [unit(p)for p in [(x,y,0)for x in (-1,1)for y in (-1.618,1.618)]]:
    for l in range(3):z[V@np.roll(c,l)>.914]=[22,13,21]
  elif j in [2,3]:
   z[abs(V[:,:,0])<.31]=[121,69,29];z[abs(V[:,:,2])<.05]=[25,25,25]
   if j==3:z[V[:,:,1]<-.35]=[33,154,178]
  elif j==5:z[np.sin(5*a+2*b)>.99]=[137,52,26]
  ob=cv2.remap(image(k,i),(uv*2).astype('f'),None,cv2.INTER_LINEAR)
  m=mask(k,i)[0 if i==478 else j];ok=cv2.remap(m.astype('uint8'),uv.astype('f'),None,cv2.INTER_NEAREST)
  dot=(V@R.T)@facing
  w=np.clip((dot-.20)/.16,0,1)*ok
  if j in (0,4):w*=.25
  z=z*(1-w[:,:,None])+np.minimum(242,ob.astype(float)*1.06)*w[:,:,None]
  if sys.argv[1]=='release':
   if name=='Numbers':
    # Only the visible sector of the front and a second view near the back have measured graphics.
    c0=np.array(spec['poses']['start'][name]['xyz']);R0=np.array(spec['poses']['start'][name]['R'])
    M0=local(k,0);t0=-np.linalg.inv(M0[:,:3])@M0[:,3];P0=c0+r*V@R0.T
    st=project(M0,P0)+[566,148]-project(M0,c0)
    zz=cv2.remap(image(k,0),(st*2).astype('f'),None,1);ok=cv2.remap(mask(k,0)[5].astype('uint8'),st.astype('f'),None,0)
    weight=np.clip(((V@R0.T)@unit(t0-c0)-.22)*6,0,1)*ok*(1-w)
    z=z*(1-weight[:,:,None])+zz*weight[:,:,None]
   if name=='Football':z*=.96
   if name=='Lime':z*=1.08
  tex(name,z)
  measured[name]=dict(frame=i,observed_texels=float((w>0).mean()),coverage_type='UV texels, remainder material prior')
if __name__=='__main__':
 for k in ['books','toys']:
  measured={};D=A/'results'/k/sys.argv[1];(D/'textures').mkdir(exist_ok=True)
  F=read(E/'fits.json')[k];spec=read(D/'spec.json')
  (books if k=='books' else toys)()
  save(D/'mapping.json',measured)
  print(k,measured['marble'] if k=='books' else measured['Numbers'])

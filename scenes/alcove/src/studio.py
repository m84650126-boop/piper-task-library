"""Counter wall. Shared local asset origins, meters and +Z. Blender 5.x background script."""
import os,math,random,bpy,json,sys,time
import numpy as np
from mathutils import Matrix,Vector
from math import sin,cos,pi,tau,sqrt,radians as rad
from pathlib import Path as P
D=P.cwd();O=D/'out';O.mkdir(exist_ok=True)
cfg=json.loads((D/'calibration.json').read_text());width,H,upper,top,yu,Y,plinth,yp,header=cfg['params'][14:]
X=width*6
args=sys.argv[sys.argv.index('--')+1:];stage=args[0] if args else 'preview'
random.seed(151);rand=random.uniform;choose=random.choice
bpy.ops.wm.read_factory_settings(use_empty=True);q=bpy.data;s=bpy.context.scene
s.unit_settings.system='METRIC'
def setup():
 p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
 for e in p.devices:e.use=e.type=='OPTIX'
 s.render.engine='CYCLES';s.cycles.device='GPU' if any(e.use for e in p.devices) else 'CPU'
 s.cycles.max_bounces=8;s.cycles.diffuse_bounces=4;s.cycles.glossy_bounces=4;s.cycles.transmission_bounces=6;s.cycles.transparent_max_bounces=12
 s.cycles.sample_clamp_indirect=4;s.cycles.use_denoising=True;s.cycles.seed=166
 s.render.use_persistent_data=True;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
setup()
s.world=q.worlds.new('Skylight');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.63,.77,1,1);bg.inputs[1].default_value=.129
M={};rgbvals={};simulation={};roots={};cols={}
def linear(hex):
 return [((int(hex[x:x+2],16)/255+.055)/1.055)**2.4 for x in (0,2,4)]+[1]
def mat(name,hex,rough=.5,metal=0,map=None,bump=0,em=0,trans=0,coat=0,sub=0):
 m=q.materials.new(name);m.use_nodes=True;M[name]=m;m.diffuse_color=linear(hex);rgbvals[name]=hex
 n=m.node_tree.nodes;l=m.node_tree.links
 bs=n.get('Principled BSDF')
 def seti(a,b):bs.inputs[a].default_value=b
 seti('Base Color',linear(hex));seti('Metallic',metal);seti('Roughness',rough);seti('Coat Weight',coat)
 if trans:
  seti('Transmission Weight',trans);seti('IOR',1.486)
 if sub:
  seti('Subsurface Weight',sub);seti('Subsurface Scale',.0014)
 if em:seti('Emission Color',linear(hex));seti('Emission Strength',em)
 if map:
  img=n.new('ShaderNodeTexImage');img.image=q.images.load(str(D/'maps'/(map+'.jpg')),check_existing=True);img.image.pack()
  img.location=(-580,240);l.new(img.outputs[0],bs.inputs['Base Color'])
  if bump:
   a=n.new('ShaderNodeBump');a.location=(-250,-80);a.inputs['Strength'].default_value=.24;a.inputs['Distance'].default_value=bump
   l.new(img.outputs['Color'],a.inputs['Height']);l.new(a.outputs['Normal'],bs.inputs['Normal'])
 return m
for i in range(6):mat('oak'+str(i),'bf9167',.525,map='oak'+str(i),bump=.00020,coat=.066)
mat('stone','a9a8aa',.325,map='stone',bump=.0008,coat=.18)
mat('quartz','eceeed',.185,coat=.38)
mat('bevel','aa744b',.47);mat('interior','b99471',.61)
mat('brass','7d8185',.41,.61);mat('track','121820',.49,.37);mat('chrome','a59d92',.31,.78)
mat('silver','dbdfe2',.22,.81);mat('gasket','211913',.76);mat('black','0b1118',.58)
mat('bone','f4f1eb',.275,coat=.24);mat('ivory','e8e3dc',.44)
mat('soil','322515',.95);mat('chip','674331',.81);mat('tray','883e2d',.48)
mat('stem','2a3413',.62);mat('stalk','43322c',.58);mat('bud','c47bb3',.43)
mat('lip','941447',.41,sub=.06);mat('heart','ffb027',.52)
for i in range(4):mat('petal'+str(i),'e5a4dc',.48,map='petal'+str(i),sub=.17)
for i in range(2):mat('leaf'+str(i),'356731',.39,map='leaf'+str(i),coat=.10)
for i,col in enumerate(['295620','43722d','477e32','658a3a','679446','275627']):mat('frond'+str(i),col,.54)
mat('card','dfae88',.58,map='paper');mat('brand','fce02b',.32,map='brand')
mat('lemon','ffcb00',.348,coat=.10);mat('honey','ad7608',.31,.16);mat('stroke','edab05',.34)
mat('blacksteel','0f141b',.19,.24,coat=.19);mat('blueblack','242934',.155,.46,coat=.35)
mat('led','fffdfa',.17,em=14);mat('warmLED','ffd18e',.15,em=18);mat('blueLED','d6eeff',.12,em=11)
mat('glass','adc1cc',.049,trans=.986);mat('wall','d9d6cd',.69);mat('window','abc6ca',.34,em=.24)
mat('red','b63318',.35,em=.36)
def collection(c):
 if c not in cols:
  cols[c]=q.collections.new(c);s.collection.children.link(cols[c])
 return cols[c]
def obj(name,data,parent=None,collection_name=None):
 ob=q.objects.new(name,data);coll=collection(collection_name)if collection_name else parent.users_collection[0];coll.objects.link(ob)
 if parent:ob.parent=parent
 return ob
def group(name,category,pos=(0,0,0),kind='static',mass=0,bounds=None,**params):
 global root
 root=obj(name,None,None,category);root.location=pos;root.empty_display_size=.035
 root['component']=name;root['mobility']=kind
 if mass:root['mass_hypothesis_kg']=mass
 roots[name]=root;simulation[name]=dict(category=category,kind=kind,p=list(pos),mass=mass,bounds=bounds,collision=[],**params)
def collision(kind,p,size,material='bevel',rot=(0,0,0)):
 simulation[root.name]['collision'].append(dict(kind=kind,p=list(p),size=list(size),material=material,rot=list(rot)))
def mesh(name,m,verts,faces,uv=None,smooth=False,bev=0):
 data=q.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
 a=obj(name,data,root);data.materials.append(M[m])
 if smooth:data.polygons.foreach_set('use_smooth',np.ones(len(data.polygons),bool))
 if uv is not None:
  layer=data.uv_layers.new(name='Surface')
  uv=np.asarray(uv,dtype='f')
  if uv.ndim==2 and len(uv)==len(verts):
   ids=np.empty(len(data.loops),'i');data.loops.foreach_get('vertex_index',ids);uv=uv[ids]
  layer.data.foreach_set('uv',uv.reshape(-1))
 if bev:
  b=a.modifiers.new('Edge radius','BEVEL');b.width=bev;b.segments=4;b.harden_normals=True
  n=a.modifiers.new('Face weighting','WEIGHTED_NORMAL');n.keep_sharp=True
 return a
def box(name,m,p,sz,r=0,rot=(0,0,0),solid=False,grain='v'):
 x,y,z=np.array(sz)/2
 v=[(a*x,b*y,c*z)for c in (-1,1)for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
 f=[[3,2,1,0],[4,5,6,7]]+[[i,(i+1)%4,4+(i+1)%4,i+4]for i in range(4)]
 uv=[]
 for i,face in enumerate(f):
  for j in face:
   xx,yy,zz=v[j];t=xx if i%2==0 or i<2 else yy;u=zz if i>=2 else yy
   if m.startswith('oak'):
    if grain=='h':t,u=u,t
    if grain=='h' and abs(u)>.55:u=u*1.04/(2*abs(u))
    pair=(t/.58+.5,u/(3.20 if grain=='tall'else 1.06)+.5)
   elif m=='stone':pair=(xx/7.05+.5,yy/2.3+.5)
   else:pair=((t/(x if i%2==0 or i<2 else y)+1)/2,(u/(z if i>=2 else y)+1)/2)
   uv.append(pair)
 a=mesh(name,m,v,f,uv,bev=min(r,min(sz)*.48));a.location=p;a.rotation_euler=rot
 if solid:collision('box',p,sz,m,rot)
 return a
def axis(d):
 return Vector(d).normalized().to_track_quat('Z','Y').to_euler()
def lathe(name,m,p,section,n=48,rot=(0,0,0),oval=1,flat=False):
 vs=[];fs=[];uv=[]
 for i,(r,z)in enumerate(section):
  for j in range(n):
   a=tau*j/n;vs.append((r*cos(a),r*sin(a)*oval,z));uv.append((j/n,i/(len(section)-1)))
   if i>0:
    k=(i-1)*n;h=(j+1)%n;fs.append((k+j,k+h,k+h+n,k+j+n))
 o=mesh(name,m,vs,fs,uv,not flat);o.location=p;o.rotation_euler=rot;return o
def cyl(name,m,p,r,h,rot=(0,0,0),n=36,solid=False):
 k=min(r*.087,h*.13,.0022);o=lathe(name,m,p,[(0,-h/2),(r-k,-h/2),(r,-h/2+k),(r,h/2-k),(r-k,h/2),(0,h/2)],n,rot)
 if solid:collision('cylinder',p,[r,h],m,rot)
 return o
def rod(name,m,a,b,r,n=16):
 v=Vector(b)-Vector(a)
 if v.length>1e-6:return cyl(name,m,(Vector(a)+Vector(b))/2,r,v.length,axis(v),n)
def sphere(name,m,p,sz,rot=(0,0,0),n=24):
 o=lathe(name,m,p,[(cos(t)*sz[0],sin(t)*sz[2])for t in np.linspace(-pi/2,pi/2,15)],n,rot,sz[1]/sz[0]);return o
def rounded(name,m,p,size,r,bev=.001,solid=False):
 # rounded rectangle extruded in Y, independent of edge polish
 w,d,h=size;v=[];f=[];uv=[]
 for side in [1,-1]:
  for n,(a,b) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
   for t in np.linspace(n*pi/2,(n+1)*pi/2,9):
    x=a*(w/2-r)+r*cos(t);z=b*(h/2-r)+r*sin(t)
    v.append((x,side*d/2,z));uv.append((x/w+.5,z/h+.5))
 f+=[list(reversed(range(36))),list(range(36,72))]
 for i in range(36):
  k=(i+1)%36;f.append((i,k,k+36,i+36))
 a=mesh(name,m,v,f,uv,bev=bev);a.location=p
 if solid:collision('box',p,size,m)
 return a
# Material batches for botanical meshes and fine curved hardware
batch={}
def add(m,vs,faces,uv=None):
 v,f,u=batch.setdefault(m,([],[],[]));idx=len(v);v.extend(vs);f.extend([tuple(idx+x for x in face)for face in faces]);u.extend(uv if uv is not None else [(0,0)]*len(vs))
def flush(prefix):
 for m,(v,f,u)in batch.items():mesh(prefix+' · '+m,m,v,f,u,True)
 batch.clear()
def tube(m,pts,r,n=7):
 v=[];f=[];pts=np.array(pts,float);la=None
 for i,p in enumerate(pts):
  normal=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];normal/=max(1e-9,np.linalg.norm(normal))
  if la is None:la=np.array([1,0,0])if abs(normal[0])<.86 else np.array([0,1,0])
  la=la-normal*(normal@la);la/=max(1e-8,np.linalg.norm(la));lb=np.cross(normal,la)
  rr=r if isinstance(r,(int,float))else r[i]
  for j in range(n):
   v.append(p+rr*(la*cos(tau*j/n)+lb*sin(tau*j/n)))
   if i:
    a=(i-1)*n+j;b=(i-1)*n+(j+1)%n;f.append((a,b,b+n,a+n))
 add(m,v,f)
def ell(m,pos,R,n=10,levels=7):
 vv=[];ff=[]
 for j,t in enumerate(np.linspace(-pi/2,pi/2,levels)):
  for i in range(n):
   vv.append(pos+np.array([R[0]*cos(t)*cos(tau*i/n),R[1]*cos(t)*sin(tau*i/n),R[2]*sin(t)]))
   if j:
    a=(j-1)*n+i;b=(j-1)*n+(i+1)%n;ff.append((a,b,b+n,a+n))
 add(m,vv,ff)
def grid(m,F,n,h):
 vs=[];fs=[];uv=[]
 for i in range(n+1):
  for j in range(h+1):
   t=i/n;b=j/h;vs.append(F(t,2*b-1));uv.append((b,t))
   if i and j:
    k=i*(h+1)+j;fs.append((k-h-2,k-1,k,k-h-1))
 add(m,vs,fs,uv)
def oak(j):return 'oak'+str(j%6)

def architecture():
 group('Envelope','01 | Architecture')
 for i in range(4):
  # Vary slabs without a continuous projection of the room.
  o=box('Honed veined stone','stone',(0,-.24-i*2.29,-.022),(8.84,2.289,.044),.00045,grain='h')
  if i%2:o.rotation_euler.z=pi
 collision('box',(0,-3.75,-.025),(8.84,9.8,.05),'stone')
 box('Dark grout','chrome',(0,-.7,-.008),(8.8,4.6,.006))
 box('Plinth brushed bronze','brass',(0,yp+.09,plinth/2),(2*X,.18,plinth),.002,solid=True)
 for sign in (-1,1):
  x=sign*(X+.215)
  box('Outer cheek',oak(1),(x,.39,1.59),(.414,.808,3.15),.004,solid=True,grain='tall')
  box('Toe return','brass',(x,.04,.057),(.409,.12,.114),.002)
  box('Inner jamb',oak(2),(sign*(X+.012),.396,1.59),(.024,.849,3.18),.0016,solid=True)
  for z in (.113,2.926):
   box('Trim detail','bevel',(x,-.017,z),(.416,.003,.004),.001)
 box('Peripheral plaster','wall',(-4.24,.46,1.57),(.9,.08,3.2),.002)
 box('Peripheral oak','oak0',(-4.25,.38,2.5),(.97,.11,.93),.002)
 box('Peripheral reveal','track',(-4.25,.322,2.49),(.97,.01,.008),.002)
 box('Window mullion front','track',(X+.45,.066,1.60),(.094,.092,3.2),.003,solid=True)
 box('Daylit glass return','window',(X+.5,-.55,1.58),(.022,3.6,3.16),.002)
 box('Window mullion','track',(X+.435,-.38,1.55),(.071,.092,3.2),.001,solid=True)
 box('Recess left corridor','wall',(-4.12,1.14,1.5),(1.18,.04,3.01),.002)
 box('Recess left skirting','brass',(-4.12,1.11,.07),(1.18,.02,.14),.001)
 group('Counter_run','01 | Architecture')
 box('Back shadow','gasket',(0,Y+.039,1.6),(2*X,.05,3.17),.002,solid=True)
 for i in range(6):
  box('Veneered lining',oak(i+3),(-X+width*(i*2+1),Y+.01,(H+upper)/2),(2*width-.0014,.02,upper-H+.04),.00056,solid=True)
 box('Polished quartz 32 mm','quartz',(0,(Y-.025)/2,H-.016),(2*X,Y+.025,.032),.002,solid=True)
 box('Apron reveal','gasket',(0,.076,H-.041),(2*X,.12,.017),.0015)
 for i in range(2):
  box('Header matching pair',oak(i+1),((-1 if not i else 1)*X/2,.119,(top+3.35)/2),(X-.003,.23,3.35-top),.0015,solid=True)
 for side,(bottom,zt,y0)in enumerate([(plinth,H-.049,0),(upper,top,yu)]):
  prefix=['Low','High'][side];depth=Y-y0-.032;yc=Y-depth/2
  box(prefix+' back','interior',(0,Y-.004,(bottom+zt)/2),(2*X,.018,zt-bottom),.001,solid=True)
  for j,z in enumerate([bottom+.009,(bottom+zt)/2,zt-.01]):
   box(prefix+' shelf',oak(2+j),(0,yc,z),(2*X,depth,.018),.001,solid=True)
  for j in range(13):
   x=width*(j-6)
   for z in [bottom,zt-.04]:box('Edge band','bevel',(x,y0+.035,z+.013),(.012,.008,.017),.001)
   box(prefix+' side',oak(j+1),(x,yc,(bottom+zt)/2),(.018,depth,zt-bottom),.001,solid=True)
  for j in range(12):
   x0=(j-6)*width;sgn=1 if j%2==0 else -1
   for z in [bottom+.106,zt-.106]:
    xx=x0+(.019 if sgn==1 else width-.019)
    box('Hinge shoe','silver',(xx,y0+.061,z),(.018,.05,.036),.002)
    cyl('Hinge knuckle','chrome',(xx,y0+.038,z),.006,.036)
  for j in range(12):
   sign=1 if j%2==0 else -1
   size=width-.005;th=.021;h=zt-bottom-.006
   x0=width*(j-6)+(.004 if sign==1 else width-.004)
   group(prefix+'_'+str(j+1).zfill(2),'02 | Lower doors' if not side else '03 | Upper doors',(x0,y0,(bottom+zt)/2),'hinge',6.55 if not side else 7.05,[size,th,h],direction=-sign,limit=86)
   xx=sign*(width/2-.004)
   box('Quarter sawn front',oak(3*j+j//2+side),(xx,.0105,0),(size,th,h),.00145,solid=True)
   for z in [-h/2+.105,h/2-.105]:
    box('Concealed hinge','chrome',(sign*.022,.023,z),(.036,.004,.037),.0014)
    cyl('Mount disc','silver',(sign*.035,.026,z),.016,.004,(pi/2,0,0))
  group('Upper_rails' if side else 'Lower_rails','01 | Architecture')
 # Sockets and braided lead
 for i,x in enumerate([-1.935,1.663]):
  z=1.505-i*.012
  for j in [-1,1]:
   xx=x+.044*j
   box('Outlet plate','ivory',(xx,Y-.005,z),(.086,.011,.086),.003)
   for dx,dz,angle in [(-.011,.012,0),(.011,.012,0),(0,-.006,0),(-.014,-.022,.58),(.014,-.022,-.58)]:
    box('Socket recess','black',(xx+dx,Y-.0111,z+dz),(.0032,.001,.009),.00048,(0,angle,0))
   box('Status mark','brass',(xx-.03,Y-.011,z+.03),(.008,.0008,.001))
 box('Plug','black',(1.619,Y-.03,1.511),(.036,.041,.024),.005)
 tube('black',[(1.619+.076*sin(t*4.46)-.028*t,Y-.046-.061*t**2.4,1.51-.388*t**1.44)for t in np.linspace(0,1,33)],.0033)
 flush('Power')
 group('Underlight','04 | Lighting')
 box('Profile','chrome',(0,Y-.085,upper-.009),(2*X-.03,.025,.016),.002)
 box('Diffuser','warmLED',(0,Y-.086,upper-.017),(2*X-.033,.024,.009),.002)
 for k in range(6):
  cyl('Recessed puck','silver',((k-2.5)*1.064,.33,upper-.003),.023,.008)
  cyl('Frosted puck','led',((k-2.5)*1.064,.33,upper-.008),.013,.003)
 group('Soffit','04 | Lighting')
 box('Soffit bulkhead',oak(0),(0,-.476,3.187),(9,.18,.477),.001,solid=True,grain='h')
 box('Black acoustic void','black',(0,-2.4,3.40),(9,5.6,.07))
 box('Beam underside',oak(4),(0,-.476,2.946),(8.94,.18,.018),.001,solid=True,grain='h')
 
 box('Track','track',(0,-1.115,3.11),(9,.064,.065),.005)
 box('Rail reveal','blueblack',(0,-1.117,3.071),(9,.044,.017),.002)
 for j in range(-3,4):
  x=-.335+j*1.477
  box('Channel','track',(x,-2.66,3.135),(.204,3.19,.04))
  box('Suspended veneer',oak(j+3),(x+.739,-2.782,3.113),(1.277,3.2,.073),.002,grain='h')
  cyl('Swivel','track',(x,-1.115,3.061),.033,.067)
  lathe('Directional downlight','track',(x,-1.115,2.897),[(.046,.015),(.046,.0),(.054,.0),(.055,.006),(.055,.161),(.053,.167),(0,.167)],n=48)
  cyl('Reflector','chrome',(x,-1.115,2.916),.044,.008)
  cyl('Light core','blueLED',(x,-1.115,2.905),.023,.01)
  tube('black',[(x-.035-.11*t,-1.11+.05*t,3.082-.022*sin(pi*t)) for t in np.linspace(0,1,9)],.004)
 cyl('Sprinkler escutcheon','chrome',(-.356,-1.401,3.094),.036,.017)
 cyl('Sprinkler pipe','silver',(-.356,-1.401,3.062),.012,.052)
 cyl('Sprinkler flange','silver',(-.356,-1.401,3.032),.02,.006)
 flush('Track cable')
def notices():
 for i,x in enumerate([-1.558,-.414]):
  group('Tent_'+str(i+1),'05 | Countertop',(x,.703,H+.0002),'free',.033,[.212,.071,.097])
  angle=-.327
  for sign in [1,-1]:
   box('Folded sign','card'if sign==1 else 'ivory',(0,-.0164*sign,.0485),(.207,.0017,.1015),.0005,(angle*sign,0,0))
  box('Folded edge','ivory',(0,0,.001),(.205,.068,.002),.00045)
  collision('box',(0,0,.049),(.205,.067,.098),'ivory')
def station():
 group('Yellow_station','06 | Devices',(1.483,.574,H+.00015),'free',6.8,[.303,.285,.403])
 rounded('Glossy ABS shell','lemon',(0,0,.204),(.30,.255,.397),.029,.005,True)
 for i in [-1,1]:
  for j in [-1,1]:
   cyl('Isolator','black',(.112*i,j*.092,.003),.014,.006,solid=True)
  box('Air intake','honey',(.15004*i,.006,.345),(.001,.073,.021),.0004)
  for j in range(6):box('Vent slat','stroke',(.15062*i,-.023+j*.011,.345),(.0005,.003,.018))
 rounded('Inset label','brand',(.028,-.1285,.34),(.168,.0026,.051),.004)
 cyl('Key switch','honey',(-.088,-.13,.34),.016,.005,(pi/2,0,0))
 cyl('Key center','lemon',(-.088,-.133,.34),.013,.002,(pi/2,0,0))
 for i in range(6):
  for j in [-1,1]:
   x=.063*j;z=.274-i*.0431
   rounded('Dock opening','honey',(x,-.1283,z),(.088,.002,.021),.010,.00045)
   rounded('Power module','stroke',(x,-.13,z),(.077,.0025,.014),.006,.0005)
   rounded('Indicator','led' if (i,j)not in [(2,-1),(5,1)] else 'lemon',(x,-.132,z+.0005),(.021,.0016,.0038),.0017)
   cyl('Status dot','bone',(x-.023,-.132,z),.00125,.001,(pi/2,0,0),12)
 box('Seam','stroke',(0,-.1285,.308),(.234,.001,.0014))
 group('Glass_display','06 | Devices',(2.016,.534,H+.0002),'free',22,[.45,.426,.761])
 for sign in [-1,1]:
  for other in [-1,1]:
   cyl('Rubber foot','black',(.179*sign,.17*other,.009),.021,.018,solid=True)
   box('Corner post','blacksteel',(.211*sign,.196*other,.384),(.029,.032,.614),.006,solid=True)
  box('Smoked side glass','glass',(.213*sign,0,.417),(.005,.368,.49),.0018,solid=True)
  box('Edge strip','blueblack',(.224*sign,0,.145),(.003,.382,.023),.001)
 rounded('Base','blacksteel',(0,0,.094),(.45,.425,.155),.016,.005,True)
 rounded('Rear vent cover','blueblack',(0,.02,.701),(.447,.397,.106),.042,.004,True)
 rounded('Top lip','blacksteel',(0,-.188,.695),(.448,.054,.102),.045,.003,True)
 cyl('Cap rim','blueblack',(0,.049,.754),.106,.022)
 sphere('Cap','blacksteel',(0,.049,.765),(.099,.103,.027))
 box('Back pane','glass',(0,.204,.412),(.37,.006,.484),.002,solid=True)
 for z in [.293,.456]:
  for y in [-.169,.17]:rod('Rack rail','silver',(-.205,y,z),(.205,y,z),.004)
  for k in range(17):
   x=-.191+.02385*k;rod('Rack wire','silver',(x,-.167,z-.002),(x,.169,z-.002),.00162,10)
  collision('box',(0,0,z),(.397,.34,.007),'silver')
  for x in [-.2,.2]:box('Shelf support','chrome',(x,0,z-.009),(.009,.351,.017),.0015)
 for z in [.293,.456]:
  rod('Rack front','silver',(-.195,-.176,z-.013),(.195,-.176,z-.013),.0023)
  for x in [-.19,-.05,.05,.19]:
   rod('Rail pin','silver',(x,-.175,z-.015),(x,-.175,z+.003),.0016)
 for x in [-.204,.204]:box('Front surround','blueblack',(x,-.214,.414),(.038,.025,.5),.007)
 box('Front glass','glass',(0,-.214,.416),(.376,.008,.452),.0015,solid=True)
 for z in [.184,.643]:box('Enamel border','blacksteel',(0,-.216,z),(.397,.022,.036),.004)
 box('Handle lip','blueblack',(0,-.221,.684),(.403,.025,.014),.003)
 box('Recess','track',(0,-.213,.687),(.382,.01,.023),.005)

def flower(pos,az,el,sz):
 front=np.array([sin(az)*cos(el),-cos(az)*cos(el),sin(el)]);up=np.array([-sin(az)*sin(el),cos(az)*sin(el),cos(el)]);right=np.array([cos(az),sin(az),0])
 phase=rand(-.32,.32)
 for k,(angle,reach,width,depth)in enumerate([(0,1.01,.36,-.09),(2.29,.94,.36,-.13),(-2.29,.94,.36,-.13),(1.28,1.02,.64,.02),(-1.28,1.02,.64,.02),(pi,.465,.25,.26)]):
  angle+=phase;f=up*cos(angle)+right*sin(angle);g=right*cos(angle)-up*sin(angle)
  def pet(t,x):
   t=.5-.5*cos(pi*t)
   w=(.015+sin(t*pi)**.47)*width*(.62+.73*t)
   return pos+sz*(f*t*reach+g*w*x+front*(depth+.185*x*x*w+.088*sin(pi*t)-.056*t+.029*sin(x*7+k)*t*w))
  grid(choose(['petal0','petal1','petal2','petal3']) if k!=5 else 'lip',pet,12,8)
 ell('lip',pos+sz*(front*.20-up*.15),np.array([.14,.17,.17])*sz)
 ell('heart',pos+sz*(front*.39-up*.098),np.array([.071,.09,.074])*sz)
 ell('petal0',pos+sz*(front*.3+up*.02),np.array([.077,.089,.115])*sz)
def greenery(which,pos,r,height,reach,tall):
 name='Orchid_west' if which==0 else 'Orchid_center'
 group(name,'05 | Countertop',pos,'free',4.6 if which==0 else 3.45,[r*2,r*2,tall])
 tray='ivory' if not which else 'tray'
 lathe('Saucer',tray,(0,0,0),[(0,0),(r*.801,0),(r*.884,.004),(r*.93,.024),(r*.96,.034),(r*.958,.039),(r*.912,.04),(r*.864,.018),(0,.018)],oval=.73 if not which else 1)
 lathe('Glazed porcelain','bone',(0,0,0),[(0,.018),(r*.84,.018),(r*.92,.032),(r*.955,.05),(r,height-.009),(r*.998,height-.002),(r*.986,height),(r*.941,height),(r*.932,height-.011),(r*.878,.06),(0,.06)],64,oval=.72 if not which else 1)
 collision('cylinder',(0,0,height*.5),[r*.94,height],'bone')
 cyl('Potting medium','soil',(0,0,height-.021),r*.91,.019).scale.y=.72 if not which else 1
 for i in range(70):
  a=rand(0,tau);v=r*sqrt(rand(.02,.78));ell(choose(['chip','soil']),(v*cos(a),.7*v*sin(a),height-.011),(rand(.004,.013),.008,.006),7,5)
 for i in range(22):
  a=tau*i/22+rand(-.13,.13);v=np.array([cos(a),sin(a),0]);u=np.array([-sin(a),cos(a),0]);b=np.array([0,0,height-.021])
  reach1=rand(1.11,1.83)*r;lift=rand(.06,.156);drop=rand(.005,.08);w=rand(.028,.05)
  def leaf(t,x):
   span=w*(.04+sin(t*pi)**.58)
   return b+v*t*reach1+u*x*span+[0,0,lift*sin(2.25*t)-drop*t**3+.6*span*abs(x)]
  grid('leaf0',leaf,18,8)
  tube('stem',[leaf(t,0)for t in np.linspace(0,.94,8)],.00095,4)
 n=9 if not which else 11
 for j in range(n):
  a=tau*j/n+rand(-.29,.29);v=np.array([cos(a),sin(a),0]);base=v*rand(.025,r*.59)+[0,0,height-.02]
  m=rand(.51,.72)*reach;stemH=tall-rand(.041,.105)
  def stalk(t):
   return base*(1-t)+t*np.array([0,0,height-.02])+v*(m*t**3+.025*t)+[0,0,(stemH-height+.02)*sin(1.64*t)]
  pts=[stalk(t)for t in np.linspace(0,1,18)]
  tube('stem',pts,.0032,7)
  stick=stalk(.59);stick[:2]=base[:2]+.033*v[:2]
  if not which:
   tube('stalk',[base+[.006,0,0],stick],.0036,7)
   for t in [.23,.37,.54]:
    b=stalk(t);ell('black',b,[.008,.007,.0037])
  for i in range(5):
   t=.60+.089*i;sz=rand(.032,.0475)
   d=rand(.015,.062);p=stalk(t)+v*d+np.array([-sin(a),cos(a),0])*(1 if i%2 else -1)*.035+[0,0,.009*i]
   tube('stem',[stalk(t),p],.0021,5)
   flower(p,rand(-.75,.75)if j%3 else a+pi/2,rand(.06,.75),sz)
  tip=stalk(1)
  tube('stem',[tip,tip+.022*v-[0,0,.003],tip+.042*v-[0,0,.012]],.0018,5)
  for i in range(2):ell('bud',tip+v*(.023*i+.019)-[0,0,.003+.009*i],[.008,.010,.009])
 flush('Phalaenopsis')
def fern(idx,pos,seed):
 group('Fern_'+idx,'05 | Countertop',pos,'free',1.12,[.19,.18,.204])
 base=.07;end=.102;h=.20;n=8;v=[];f=[]
 for z,r,a in [(0,base,0),(h,end,.38),(h,end-.007,.38),(.05,.064,0)]:
  for i in range(n):v.append([cos(i*tau/n+a)*r,sin(i*tau/n+a)*r,z])
 for j in range(3):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n
   f.extend([[a,b,b+n],[a,b+n,a+n]])
 f.append(list(range(n))[::-1]);mesh('Faceted white planter','bone',v,f,bev=.0008)
 cyl('Soil','soil',(0,0,h-.017),.087,.014);collision('cylinder',(0,0,.1),[.081,.2],'bone')
 for i in range(47):
  a=tau*i/47+rand(-.26,.26);v=np.array([cos(a),sin(a),0]);u=np.array([-sin(a),cos(a),0]);lift=rand(.047,.183);reach=rand(.131,.292)
  drop=rand(.01,.093) if i%6 else rand(.17,.207);bend=rand(-.075,.075)
  def pt(t):return v*(.023+t*reach)+u*(bend*t*t)+np.array([0,0,h-.012+lift*(1-(t-1)**2.0)-drop*t**3+.027*t])
  tube('stem',[pt(t) for t in np.linspace(0,1,13)],.00134,5)
  for t in np.linspace(.31,.99,10):
   p=pt(t);ln=.047*(1.2-t*.67);m=choose(['frond'+str(i)for i in range(6)])
   for sign in [-1,1]:
    p2=p+sign*u*ln+v*(ln*.32)+[0,0,.008]
    tube(m,[p,p2],.00055,3)
    for u0 in [.18,.42,.68,.94]:
     origin=p*(1-u0)+p2*u0
     for side in [-1,1]:
      d=v*(.0135*side)+sign*u*.006+[0,0,rand(-.007,.008)]
      width=np.cross(d,[0.,0.,.40]);add(m,[origin,origin+d*.46+width,origin+d+.003*v,origin+d*.59-width],[[0,1,2,3]])
 flush('Fern compound leaf')
def lamp(name,p,target,energy,size,color=(1,1,1),kind='AREA',width2=None):
 l=q.lights.new(name,kind);l.energy=energy;l.color=color;l.specular_factor=.25 if name=='Softbox'else 1.0
 a=obj(name,l,None,'07 | Photometry');a.location=p
 a.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
 if kind=='SPOT':l.spot_size=size;l.spot_blend=.75;l.shadow_soft_size=.036
 else:
  l.shape='DISK' if width2 is None else 'RECTANGLE';l.size=size
  if width2 is not None:l.size_y=width2
def lights():
 lamp('Softbox',(-1.1,-3.35,2.64),(-.48,0,1.48),49,4.1,(1,.87,.747),width2=2.05)
 lamp('Daylight',(3.49,-2.55,2.10),(2.07,0,1.36),64,2.06,(.61,.79,1),width2=2.1)
 lamp('Window',(3.68,-.54,1.77),(2.57,.25,1.38),35,.81,(.63,.92,1),width2=1.78)
 lamp('Header wash',(0,-.372,3.041),(0,-.005,3.068),6.4,6.8,(1,.45,.171),width2=.134)
 lamp('Left spill',(-3.87,-1.26,2.87),(-3.62,0,1.26),8,1.66,(1,.77,.53))
 lamp('Cold fill',(-.51,-4.59,2.53),(0,0,2.23),29,3.8,(.70,.81,1))
 for i in range(6):
  x=(i-2.5)*1.106
  lamp('Warm strip',(x,Y-.116,upper-.035),(x,Y-.069,upper-.21),1.21,1.105,(1,.631,.315),width2=.022)
  lamp('Undercabinet',(x,.309,upper-.017),(x,.43,H),34,.77,(.43,.713,1),'SPOT')
 for j,x in enumerate([-2.806,-1.691,-.537,.652,1.775,2.89]):
  lamp('Counter pools',(x,.278,upper-.024),(x-.088,.534,H+.07),[38,28,34,28,30,34][j],.785,(.46,.72,1),'SPOT')
 lamp('Raking light',(-2.725,.177,1.91),(-3.045,.49,1.61),6.6,.81,(.61,.76,1),'SPOT')
 lamp('Raking light',(-.45,.18,1.907),(-.70,.495,1.425),8.8,.72,(.61,.76,1),'SPOT')
 lamp('Floor bounce',(.18,-2.62,2.64),(.56,-1.87,0),69,3.04,(.55,.76,1),width2=1.96)
 for x in [-1.817,-.34,1.137,2.61]:
  lamp('Downlight',(x,-1.119,2.887),(x,-.98,0),31,1.2,(.52,.74,1),'SPOT')
def cameras():
 for j,dct in enumerate(cfg['cameras']):
  a=obj('Photo_'+str(j+1),q.cameras.new('Solved'),None,'08 | Cameras')
  a.location=dct['position'];a.rotation_euler=Matrix(dct['rotation']).to_euler()
  a.data.lens=dct['lens'];a.data.sensor_width=36;a.data.sensor_fit='HORIZONTAL';a.data.clip_start=.02
 for name,pos,t,lens in [('Detail',(1.56,-1.55,1.375),(1.78,.53,1.328),46),('Bloom',(-1.6,-.54,1.483),(-.741,.54,1.334),55),('Oblique',(-3.22,-3.85,1.69),(-.15,.21,1.49),24),('Overview',(.0,-5.94,1.63),(0,0,1.62),28)]:
  a=obj(name,q.cameras.new(name),None,'08 | Cameras');a.location=pos;a.rotation_euler=(Vector(t)-Vector(pos)).to_track_quat('-Z','Y').to_euler();a.data.lens=lens;a.data.clip_start=.02
 s.camera=q.objects['Photo_2']
def render(cam,key,w,samples,ratio=.75):
 s.camera=q.objects[cam];s.render.resolution_x=w;s.render.resolution_y=int(w*ratio);s.cycles.samples=samples
 s.render.filepath=str(O/(key+'.png'));bpy.ops.render.render(write_still=True)
 print('DONE',key,flush=True)
def main():
 architecture();station();notices()
 greenery(0,(-3.039,.452,H+.00015),.197,.214,.276,.753)
 greenery(1,(-.748,.535,H+.00015),.161,.237,.248,.556)
 fern('west',(-2.323,.527,H+.00015),12);fern('east',(.338,.475,H+.00015),19)
 lights();cameras()
 print('SCENE',len(q.objects),'objs',flush=True)
 (O/'scene.json').write_text(json.dumps(dict(groups=simulation,colors=rgbvals,top=H,span=X*2),indent=2))
 if stage=='preview':
  for i in [2,1]:render('Photo_'+str(i),'preview'+str(i),1160,12)
  return
 if stage in ('model','complete'):
  s.render.resolution_x=2160;s.render.resolution_y=1620;s.cycles.samples=64;s.render.filepath='//view.png'
  for im in q.images:
   if im.packed_files:
    im.filepath='//maps/'+im.name
    for pf in im.packed_files:
     if not pf.is_property_readonly('filepath'):pf.filepath=im.filepath
  bpy.ops.wm.save_as_mainfile(filepath=str(O/'counter.blend'),compress=True,relative_remap=False)
  bpy.ops.export_scene.gltf(filepath=str(O/'counter.glb'),export_format='GLB',export_apply=True,export_extras=True,export_lights=False,export_cameras=True,export_yup=True)
  if stage=='model':return
 if stage in ('beauty','complete'):
  for i in [2,1]:render('Photo_'+str(i),'photo'+str(i),2264,48)
  render('Oblique','side',1856,40,.612)
  render('Detail','display',1456,40,.72)
  render('Bloom','orchid',1456,40,.72)
 if stage in ('motion','complete'):
  poses=json.loads((D/'states.json').read_text())
  for k,info in poses.items():
   ob=roots[k];ob.rotation_mode='QUATERNION';ob.location=info[:3];ob.rotation_quaternion=info[3:]
  render('Oblique','opened',1856,40,.612)
if __name__=='__main__':main()

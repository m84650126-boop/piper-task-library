"""Session-authored scene proposals. Positions in registered SI coordinates.
Objects and collision proxies share body-local coordinates in every export.
"""
import json,math,sys,hashlib
from pathlib import Path
from math import sin,cos,pi
def world(case,revision):
 parts=[];bodies={};contacts=[];helpers=[]
 def put(kind,tag,loc,mat,body=None,**extra):
  parts.append(dict(kind=kind,id=tag,position=loc,material=mat,body=body,**extra))
 def contact(tag,loc,size,body=None,angle=0,kind='box',pitch=0):
  contacts.append(dict(id=tag,position=loc,size=size,body=body,angle=angle,kind=kind,pitch=pitch))
 def box(tag,loc,size,mat,bev=.001,body=None,angle=0,collide=False):
  put('box',tag,loc,mat,body,size=size,bevel=bev,angle=angle)
  if collide:contact(tag,loc,size,body,angle)
 def cyl(tag,loc,r,h,mat,body=None,axis='z'):
  put('cylinder',tag,loc,mat,body,radius=r,height=h,axis=axis)
 def line(tag,pts,r,mat):
  put('tube',tag,[0,0,0],mat,points=pts,radius=r)
 def rev(tag,loc,profile,mat,body=None):
  put('revolve',tag,loc,mat,body,profile=profile)
 def rigid(name,loc,kg,angle,source):
  bodies[name]=dict(position=loc,angle=angle,mass=kg,evidence=source,mass_source='engineering assumption',reset='initial pose before externally imposed forces')
 def cupwall(id,r0,r1,h):
  for j in range(24):
   a=j*2*pi/24;r=(r0+r1)/2
   contact(id+'_wall'+str(j),[r*cos(a),r*sin(a),h/2+.002],[.003,2*pi*r/24+.0004,h],id,a,pitch=math.atan2(r1-r0,h))
  contact(id+'_base',[0,0,.002],[r0,.004],id,kind='cylinder')
 if case=='cup':
  box('backwall',[0,.809,.2],[2.36,.034,1.68],'chalk',0,collide=True)
  box('leftwall',[-.946,.25,.1],[.02,1.05,1.6],'chalk',0,collide=True)
  box('floor',[0,0,-.407],[2.38,1.6,.03],'limestone',.001,collide=True)
  for z,d,h,m in [(-.354,.011,.076,'baseboard'),(-.323,.014,.005,'nickel'),(-.37,.014,.003,'nickel')]:
   box('skirt',[0,.786,z],[2.36,d,h],m)
  box('table',[.062,.118,-.023],[.964,.596,.042],'birch',.004,collide=True)
  for x in [-.355,.48]:
   for y in [-.111,.348]:box('leg',[x,y,-.217],[.047,.047,.346],'baseboard',.003,collide=True)
  box('woven_cover',[.062,.118,-.001],[.964,.596,.002],'print',.0009,collide=True)
  box('front_drop',[.062,-.18,-.048],[.964,.003,.092],'azure')
  box('left_drop',[-.42,.118,-.04],[.003,.596,.079],'navy')
  for ix in [.066,.486]:
   box('outlet',[ix,.786,-.022],[.086,.012,.086],'socket',.005)
   if ix>.3:box('switch',[ix,.779,-.022],[.067,.005,.068],'chalk',.0015)
  for x in [.046,.061]:box('slot',[x,.779,-.005],[.003,.002,.012],'black')
  cyl('plug',[.083,.765,-.039],.015,.032,'socket',axis='y')
  line('supply',[[.083,.75,-.038],[.081,.745,-.085],[.044,.706,-.184],[-.035,.629,-.25],[-.064,.469,-.1],[-.059,.405,-.012]],.00165,'cord')
  for j,(x,y,z,w,d,h) in enumerate([(.862,.598,-.218,.302,.366,.342),(.949,.6,.073,.32,.334,.24)]):
   box('carton',[x,y,z],[w,d,h],'card',.006,angle=-.17,collide=True)
   box('label',[x-.036,y-.012,z+h/2+.001],[.145,.104,.001],'paper',0,angle=-.22)
   box('tape',[x+.033,y-.003,z+h/2+.0008],[.049,d,.001],'tape',0,angle=-.17)
   box('waybill',[x-.022,y-d*.5-.005,z],[.09,.003,.086],'paper',0,angle=-.17)
  for id,x,y,mat in [('Vessel_1',-.055,.247,'azure'),('Vessel_2',.121,.239,'ceramic')]:
   rigid(id,[x,y,.00001],.138,0,'two separate visible rims, development frames 0 and 14; exterior partly occluded')
   h=.049;r=.044
   rev('body',[0,0,0],[(0,0),(.027,0),(.029,.002),(.03,.008),(.034,.011),(.039,.023),(.042,.033),(r,h-.001),(r-.002,h)],mat,id)
   rev('inside',[0,0,0],[(r-.002,h),(.0405,.046),(.038,.031),(.035,.021),(.030,.013),(.025,.008),(0,.007)],'porcelain',id)
   rev('rim',[0,0,0],[(.040,.048),(.041,.05),(.0435,.05),(.0447,.048),(.0444,.043),(.043,.042)],'cobalt',id)
   cupwall(id,.029,.042,.046)
 else:
  # Continuous countertop around a real aperture. No solid surface under either opening.
  def plate(tag,x0,x1,y0,y1):
   box(tag,[(x1+x0)/2,(y1+y0)/2,-.02],[x1-x0,y1-y0,.04],'granite',.002,collide=True)
  plate('left_counter',-.09,.448,.174,.818);plate('right_counter',1.218,1.51,.174,.818)
  plate('front_counter',.448,1.218,.174,.284);plate('rear_counter',.448,1.218,.75,.818)
  box('tile_wall',[.71,.833,.41],[1.6,.03,.82],'tile',.0001,collide=True)
  box('side_wall',[1.529,.447,.30],[.038,.767,1.43],'chalk',.005,collide=True)
  box('side_trim',[1.511,.264,.28],[.03,.069,1.4],'nickel',.0015)
  box('upper_cabinet',[.71,.668,.96],[1.6,.3,.3],'cabinet',.004,collide=True)
  box('outlet',[.552,.809,.641],[.084,.014,.084],'socket',.003)
  for a in [-1,1]:cyl('socket_hole',[.552+a*.01,.8,.641],.003,.01,'black',axis='y')
  box('front_lip',[.711,.172,-.032],[1.592,.006,.021],'cabinet')
  box('lower_cabinet',[.71,.486,-.458],[1.59,.58,.77],'cabinet',.004,collide=False)
  for x in [.09,.52,.95,1.38]:
   box('door',[x,.19,-.396],[.42,.02,.685],'cabinet',.005)
   box('handle',[x,.174,-.1],[.20,.013,.012],'nickel')
  for n,x in enumerate([.639,1.024]):
   put('basin','basin'+str(n),[x,.517,0],'steel',rings=[[.384,.464,.008,.036],[.356,.423,.014,.052],[.338,.403,.008,.052],[.325,.389,-.009,.05],[.3,.36,-.154,.05],[.288,.348,-.173,.05],[.257,.313,-.187,.05],[.191,.26,-.19,.05]])
   contact('base'+str(n),[x,.517,-.196],[.329,.39,.012])
   for side in [-1,1]:
    contact('edge',[x+.169*side,.517,-.086],[.02,.398,.198])
    contact('edge',[x,.517+.201*side,-.086],[.337,.019,.198])
   cyl('drain',[x,.532,-.187],.051,.006,'nickel')
   cyl('drainwell',[x,.532,-.182],.042,.004,'black')
   cyl('plug',[x,.532,-.179],.015,.008,'nickel')
   if n==0:
    for j in range(18):
     a=2*pi*j/18;box('grate',[x+.031*cos(a),.532+.031*sin(a),-.179],[.02,.004,.003],'nickel',.001,angle=a)
  for x in [.459,.831,1.207]:box('rim',[x,.517,.002],[.022,.451,.009],'steel',.004,collide=True)
  for y in [.3,.738]:box('flange',[.831,y,.002],[.772,.038,.009],'steel',.004,collide=True)
  x=.869
  cyl('mount',[x,.807,.235],.026,.018,'steel',axis='y')
  cyl('spigot',[x,.755,.234],.016,.1,'nickel',axis='y')
  cyl('valve',[x,.737,.265],.009,.074,'steel')
  line('flexneck',[[x,.711,.24],[x,.693,.339],[.831,.65,.405],[.763,.609,.422],[.688,.583,.361],[.637,.577,.259]],.010,'nickel')
  cyl('aerator',[.637,.577,.24],.015,.038,'steel')
  for i in range(7):
   h=i/6;contact('neck',[.865-.225*h,.699-.122*h,.24+.172*sin(h*pi)],[.024,.024,.052])
  rigid('Holder',[1.314,.719,.00001],.145,0,'violet tub, wall side, 0/210/314')
  rev('caddy',[0,0,0],[(0,0),(.059,0),(.064,.009),(.069,.049),(.069,.07),(.064,.071),(.059,.06),(.057,.009),(0,.009)],'plum','Holder')
  cupwall('Holder',.059,.067,.067)
  rigid('Detergent',[1.441,.698,.00001],.315,0,'green detergent, 0/314; liquid level uncertain')
  rev('detergent',[0,0,0],[(0,0),(.037,0),(.041,.006),(.042,.136),(.039,.153),(.031,.164),(.016,.184),(.015,.202),(0,.202)],'jade','Detergent')
  cyl('label',[0,0,.134],.0424,.036,'lemon','Detergent')
  cyl('cap',[0,0,.203],.016,.02,'lime','Detergent')
  contact('detergent',[0,0,.105],[.042,.21],'Detergent',kind='cylinder')
  for i,(x,y,z,a) in enumerate([(1.053,.773,.0065,.01),(1.267,.531,0,-1.01),(1.357,.37,0,1.48),(1.029,.412,-.19,.08)]):
   id='Sponge_'+str(i+1);rigid(id,[x,y,z+.00001],.022,a,'0, 210 and 314; fourth item location inferred from retrieval; two rigid visual layers')
   box('foam',[0,0,.012],[.114,.074,.024],'foam',.004,id)
   box('scouring',[0,0,.0265],[.114,.074,.005],'fiber',.0015,id)
   contact('sponge',[0,0,.0145],[.114,.074,.029],id)
  put('cloth','rag',[.602,.257,.012],'paper')
 return dict(case=case,revision=revision,parts=parts,bodies=bodies,contacts=contacts,units='m, kg, s',limitations=['support shapes partly inferred','No measured friction or inertia','Cloth is visual only; sponges have rigid cores','No robot or prescribed trajectory'])
if __name__=='__main__':
 case=sys.argv[1];q=world(case,0);q['registration']=hashlib.sha256(Path('registration.json').read_bytes()).hexdigest()
 Path('world.json').write_text(json.dumps(q,indent=1))

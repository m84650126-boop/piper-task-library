from constraints import *
from shelf_base import p
groups=apply_context('shelf')
assert {'empty','structure','tray','lower','upper'}<=groups
obj={s['name']:s for s in p['shapes']}
# Two independent edges can move in depth, subject to preserved support levels and minimum usable spacing.
coefs,report=registration([['12L',463,564.5,586.5],['12R',420,559.5,580.5]],[-.021,.4315,-.018,.200],[-.026,.409,-.010,.19],[.032,.455,.075,.242],[.023,.011,.041,.012])
y1,z1,y0,z0=coefs
# Compensate finite lip and bevel: actual edge offsets from the same-view trial render.
y1-=.010;y0-=.006
report['applied_fronts']=[y1,y0]
# The front edge occupies the full returned interval, with the bottom running behind the very front lip.
for t,front,z in [(0,y0+.012,z0+.046),(1,y1+.012,z1+.0045)]:
 old=[.246,.436][t];dz=z-old;side=.441-front
 for j in range(3):
  n=f'R{j}{t}'
  for key in [n+'Deck',n+'Fold',n+'Edge',n+'Rivet0',n+'Rivet2',n+'Flange']:
   v=obj[key];v['xyz'][2]+=dz
   if key.endswith('Deck'):
    v['size'][1]=side;v['xyz'][1]=.441-side*.5
   elif not key.endswith('Flange'):v['xyz'][1]+=front+.009
 for a in p['collision']:
  if a['root']=='Room' and abs(a['xyz'][2]-old+.013)<1e-6:
   a['size'][1]=side;a['xyz'][1]=.441-side*.5;a['xyz'][2]+=dz
for v in p['shapes']:
 n=v['name']
 if n.startswith('Back'):v.update(color='707585')
 if n.startswith('Column'):v['size'][0]=.009
 if n.endswith('Flange'):v.update(color='898b96')
 if n.startswith('Grout'):v['size'][0]=.0031
 if n.endswith('Edge'):v.update(color='a74535')
 if n.startswith('R')and n.endswith('Fold'):v['size'][0]=.85
 if n.startswith('R')and n.endswith('Deck'):v.update(fill=.32)
 if n=='Stain':v.update(xyz=[.302,.034,.6302])
obj['Porcelain'].update(color='a1a3a4',fill=.54)
for j in range(3):
 add('PanelSeam'+str(j),[(j-1)*.872,.429,1.085],[.855,.004,.0035],'34313c',b=0)
 # brushed highlight on the turned edge
 for a,z in enumerate([1.,1.316]):
  add(f'Metal{j}_{a}',[(j-1)*.872,-.012,z-.001],[.858,.007,.006],'dfdcec',rough=.29,b=.001)
# Suppress explicit negatives, remove duplicate block families and replace with traced components.
remove('Crate','Scour','Pot','Stock','Pack','Label','HalfPack','Tool','SpareBox','Pouch','Coil','RollLid','PinkLoop','Bundled','BagLabel')
remove('Plastic','Dish','FlangePlate')
# bottom stock occupies the spacing between shelves. y0 is measured at the outside edge.
for j in range(11):
 c=['b09a67','55729c','acbbaf','3a468d','93bac0','875838'][j%6]
 h=.081+.019*cos(2*j)
 add('Boxed'+str(j),[-.641+j*.125,y0+.094,z0+.046+h*.5],[.116,.154,h],c,b=.009,a=.03*sin(j))
 add('Stamp'+str(j),[-.641+j*.125,y0+.016,z0+.064],[.053,.005,.015],'b7bead')
# actual open cavities. Walls are a turned surface with a solid base.
def turned(tag,x,y,z,levels,c,angle=0):
 V=[];F=[];N=48
 for r,h in levels:
  for j in range(N):V.append([r*cos(2*pi*j/N),r*sin(2*pi*j/N),h])
 for a in range(len(levels)-1):
  for j in range(N):
   b=a*N+j;e=a*N+(j+1)%N;F.append([b,e,e+N,b+N])
 add(tag,[x,y,z],[.2,.13],c,kind='sheet',V=V,V2=V,F=F,UV=[[0,0]]*len(V),thick=0,b=0,rough=.185,fill=.64,a=angle)
for j,(x,c,r)in enumerate([(-.13,'b53c25',.084),(.211,'9d5941',.100),(.411,'255aa2',.084),(.738,'b24b65',.096)]):
 z=z1+.005;y=y1+.068
 turned('Basin'+str(j),x,y,z,[(.001,0),(r*.53,0),(r,.08),(r,.100),(r-.008,.101),(r-.011,.083),(r*.49,.009),(.001,.009)],c)
 add('Glaze'+str(j),[x,y,z+.101],[r-.004,.0033],c,kind='torus',rough=.075,fill=.88)
 add('Bail'+str(j),[x-.049,y-.056,z+.034],[.058,.051,.018],c,a=.43,b=.009)
 if j<2:add('WhiteMark'+str(j),[x-.025,y-r+.017,z+.067],[.007,.005,.032],'b8a697',a=.10)
warp('Blister',0,[[339,565],[375,559],[377,590],[337,591]],106,104)
for j in range(3):
 x=-.35+.052*j;z=z1+.007
 add('Blister'+str(j),[x,y1+.061,z+.04],[.05,.123,.08],'898993','Blister',rough=.13,b=.012,fill=.73)
 add('Clear'+str(j),[x,y1+.061,z+.041],[.053,.128,.082],'9eabc3',rough=.076,b=.009,glass=.76)
 add('TieGreen'+str(j),[x-.008,y1+.001,z+.06],[.018,.006,.075],'56af37',b=.002,a=R(.14,'y'))
# the floor parcel has a printed face and pale rim
warp('FloorPrint',212,[[931,625],[959,641],[954,699],[895,645]],160,128)
for j in range(2):
 add('Dish'+str(j),[.863,-.149,.358+.026*j],[.144,.023],'a69fa1','FloorPrint',kind='cylinder',face='+z',fill=.74)
 add('DishRim'+str(j),[.863,-.149,.37+.026*j],[.14,.009],'c7c7c2',kind='torus')
# Three curled wraps, holes visible along the dominant line of sight
for j in range(3):
 x=.555-.032*j;y=.10+.084*j;z=.703+.012*j
 c=['c37999','df8a89','98669a'][j];rot=R(-.55)@R(.826,'x')
 turned('Curl'+str(j),x,y,z,[(.030,-.049),(.054,-.049),(.054,.047),(.030,.047),(.030,-.049)],c,rot)
 add('FoldEnd'+str(j),[x-.009,y-.029,z-.029],[.084,.102,.022],c,b=.01,a=R(.49)@R(-.19,'y'))
 add('CurlSeam'+str(j),[x-.017,y-.034,z+.018],[.043,.006],c,kind='torus',a=rot)
# open carton partition and mixed tools
for j in range(2):
 n='CardWall'+str(j);v=obj[n];v.update(xyz=[.633+j*.248,.141,.705],size=[.009,.29,.15],color='a3967c')
for a in p['collision']:
 if abs(a['xyz'][2]-.69)<.001 and abs(a['size'][0]-.01)<.001:
  a.update(xyz=[.633 if a['xyz'][0]<.7 else .881,.141,.705],size=[.009,.29,.15])
 if np.allclose(a['xyz'],[.70,.153,.644]):a['xyz'][0]=.757
obj['Cell']['xyz'][0]=.757
for j in range(11):
 o=obj['Marker'+str(j)]
 o['xyz'][0]+=.046;o['xyz'][2]+=.013*cos(j*3.3);o['xyz'][1]+=.020*sin(j)
 if j%2==0:add('Band'+str(j),[o['xyz'][0],.094,.683],[.013,.061],'eee2dc',kind='cylinder',a=R(pi/2,'x'))
for j in range(9):
 add('Stick'+str(j),[.663+.022*j,.144,.698+.008*cos(j)],[.014,.216],['222327','dc356b','beb830','bbad8d','d8e9ef'][j%5],kind='cylinder',a=R(-.155+.076*sin(j))@R(pi/2,'x'))
for j in range(4):
 add('PaperSide'+str(j),[1.036+.139*cos(pi*j/2),.15+.14*sin(pi*j/2),.718],[.009,.286,.176],'816853',a=pi*j/2)
add('PaperBase',[1.036,.15,.644],[.269,.274,.027],'665445')
add('Tab',[.989,.029,.787],[.113,.149,.008],'776250',a=R(.20)@R(.42,'x'))
# Rotate upper tray about its center. Entire visual group and guide box have identical yaw.
pivot=np.array([.508,.17,1.]);M=R(.415)
for o in p['shapes']:
 if o['name'].startswith('Tray'):
  o.update(xyz=pivot+M@(o['xyz']-pivot)+[.018,-.014,0],R=M@o['R'])
  if 'Lip'in o['name']:o.update(color='cbc9bd',rough=.16,metal=.71,fill=.68)
for a in p['collision']:
 if np.allclose(a['xyz'],[.508,.17,1.057]):a.update(R=M@a['R'],xyz=a['xyz']+np.array([.018,-.014,0]))
for j,(u,v) in enumerate([([.42,.347,1.104],[.745,.283,1.213]),([.461,.319,1.101],[.606,.361,1.24]),([.612,.352,1.22],[.755,.282,1.18])]):
 tube('RearStem'+str(j),u,v,.007,'28252a',metal=.32)
add('Timber',[.60,.318,1.152],[.366,.047,.026],'633426',a=R(-.092)@R(-.252,'y'))
add('Telltale',[.415,.034,1.065],[.011,.046],'8a3526',kind='cylinder')
add('PriceTag',[.517,.126,1.097],[.049,.025,.0018],'e8e3ca',a=-.59)
add('PriceInk',[.513,.127,1.098],[.020,.008,.0018],'241a1a',a=-.59)
for j in range(7):
 o=obj['Pads'+str(j)];o['size']=[.169,.18,.02];o.update(xyz=[.793,.237,1.011+.021*j],color=['a82751','779938','a62855'][j%3],fill=.46)
 obj['Pads'+str(j)]['bevel']=.009
obj['Carton'].update(xyz=[.963,.148,1.082],size=[.177,.259,.164],fill=.59)
for a in p['collision']:
 if np.allclose(a['xyz'],[.945,.203,1.088]):a.update(xyz=[.963,.148,1.082],size=[.177,.259,.164])
add('CartonLid',[.964,.155,1.167],[.178,.264,.006],'9d9c60')
# gray fibre stacks; keep rolled edges visible
for j in range(12):
 o=obj['Cloth1_'+str(j)];o.update(xyz=[-.276+.002*cos(j*2),.330,1.006+j*.012],size=[.221,.210,.012],color='818492',fill=.42)
for a in p['collision']:
 if abs(a['xyz'][1]-.334)<.001:a.update(xyz=[-.276,.330,1.072],size=[.221,.210,.144])
for j in range(2):
 cord('Thread'+str(j)+'_',[[ -.276+.098*cos(a),.325+.076*sin(a),1.144+.013*j+.008*sin(2*a)]for a in np.linspace(0,pi*2,18)],.0022,'c1bdb1')
# containers and basket decals. Remove second overlapping pile from the blue basket.
for j in range(5,11):
 for n in ['Tub'+str(j),'Tub'+str(j)+'Rim']:
  o=obj[n];o['xyz'][0]=.350;o['xyz'][1]-=.024;o['size'][0]+=.058
for n in ['Tub13','Tub13Rim','Tub14','Tub14Rim']:
 obj[n]['xyz'][0]+=.096
obj['Tub13'].update(color='29439f',skin='',fill=.76)
for j in range(4):
 add('ClearBins'+str(j),[.628,.18,1.453+.02*j],[.203,.201,.023],['8e91a1','aca9a2','adb2aa','77919a'][j],b=.009)
for j in range(11):
 for h in range(2):add('Slot'+str(j)+'_'+str(h),[.535+.0168*j,.051,1.339+.034*h],[.005,.005],'232547',kind='cylinder',a=R(pi/2,'x'))
add('IvoryBase',[-.158,.139,1.322],[.262,.264,.012],'d4c5ae',fill=.71)
add('IvoryLip',[-.152,.139,1.419],[.28,.279,.009],'e0cda5',fill=.67)
for n in ['Tub0','Tub0Rim']:obj[n]['xyz'][2]+=.009
for n in ['Tub1','Tub1Rim']:obj[n]['xyz'][2]+=.009
for n in ['Tub0','Tub1','Tub2','Tub3','Tub4','Tub5']:obj[n]['fill']=.66
for j in range(4):
 add('FoilFront'+str(j),[-.562,.017,.651+.041*j],[.231,.016,.041],'9a9285','Foil',.23,b=.007,face='-y',fill=.64,a=R(.07*sin(j*2)))
add('FoilBand',[-.554,.009,.717],[.24,.004,.142],'d1e0f5',glass=.88,rough=.08)
# Thin separated gray cloth layers and accurately oriented wheels
for j,(x,y) in enumerate([(.597,.031),(.404,.070),(.624,.202),(.43,.216)]):
 for label in ['TrayWheel','TrayPin']:
  a=obj[label+str(j)];a['xyz'][0]=x;a['xyz'][1]=y-(.016 if label=='TrayPin' else 0)
  a['R']=R(-.77)@R(pi/2,'x')
 tube('Bracket'+str(j),[x,y,1.045],[.535+(x-.535)*.68,.152+(y-.152)*.55,1.065],.009,'452419',metal=.62)
for j in range(5):
 o=obj['Cloth0_'+str(j)];o.update(xyz=[-.282,.129,1.004+j*.008],size=[.203,.192,.009],fill=.22)
for o in p['collision']:
 if abs(o['xyz'][1]-.116)<.001:o.update(xyz=[-.282,.129,1.02],size=[.204,.193,.04])
for j in range(3):
 add('PaperSeal'+str(j),[-.513,.084,1.038+.067*j],[.104,.005,.044],'8e7571','RollMark' if j<2 else 'Strip',face='-y',a=R(.49)@R(.06,'y'),b=.003)
obj['Carton'].update(face='all',color='989897')
warp('FrontGraphic',212,[[885,294],[959,317],[949,374],[862,350]],150,120)
add('PrintedSide',[.872,.118,1.082],[.007,.19,.15],'978575','FrontGraphic',face='-x',b=.002,fill=.63)
for j in range(5):
 add('Films'+str(j),[-.54,.011,.658+.041*j],[.171,.008,.037],'b0b1b9','Foil',b=.003,a=R(.114*sin(j))@R(.05,'y'),face='-y',fill=.58)
# Retain visual variation across the lower utensil cluster
for j in range(5):
 add('ItemPrint'+str(j),[.679+j*.038,.111,.718],[.024,.109,.009],'bda594','Grad',b=.003,a=R(-.09+.11*sin(j))@R(.04,'x'),face='+z')
for j in range(5):
 add('InsetLip'+str(j),[-.119+j*.104,y0+.018,z0+.097],[.072,.014,.087],['947f64','586a9b','5e8e86','818295','92614c'][j],b=.006)
remove('Grout0','Grout1','Grout3','Grout4')
obj['Grout2']['xyz'][0]=.047
p['lights'][0][2]=5.4;p['lights'][1][2]=.85
p['fill']=.245
for n in ['R00Fold','R01Fold','R10Fold','R11Fold','R20Fold','R21Fold']:
 obj[n]['size'][2]=.032
 obj[n]['xyz'][2]-=.004 if n[2]=='0' else -.004
for j in range(5):
 add('SmallBand'+str(j),[-.145+.11*j,y0+.012,z0+.130],[.093,.025,.032],['80624c','3c478e','91a2a1','45312b','497d9a'][j],b=.004)
for j in range(2):
 add('Wrapped'+str(j),[-.679,.124,.669+.074*j],[.19,.16,.073],'b6b5b1',b=.032,a=.23)

p['feedback']=dict(rail=report,applied=sorted(groups))

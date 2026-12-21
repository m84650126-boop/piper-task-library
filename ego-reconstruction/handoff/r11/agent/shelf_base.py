from design import *
stage=sys.argv[1];v=stage!='first'
B=R(1.366);p=scene('shelf',stage,np.array([-1.25,.986,-1.51])+B@[-.006,-.153,0],B@R(-.18,'x'))
p.update(fill=.315 if v else .47,ambient=[.09,.103,.133])
# Five display levels and individual shelf lips. Tall, densely stocked gondola.
noise('Enamel','a5acbc',[(7,9,3),(270,320,1.25)])
noise('Steel','656978',[(7,13,3),(360,380,1.2)])
noise('Red','741e12',[(4,5,4),(260,80,3)])
noise('Foam','dfd93b',[(9,11,3),(462,382,7)],192,224)
noise('Microfiber','656b76',[(9,9,3),(66,21,3),(440,420,8)],192,192)
add('Porcelain',[0,0,-.018],[4,4,.036],'84848b',rough=.26,coll=True)
for j in range(-2,3):add('Grout'+str(j+2),[.02+.59*j,0,.0001],[.002,4,.0001],'37353c',b=0)
levels=[.246,.436,.63,1.,1.316]
for j in [-1,0,1]:
 x=.872*j
 add('Back'+str(j+1),[x,.451,.902],[.869,.021,1.73],'676a78','Steel',coll=True)
 for t,z in enumerate(levels):
  col=f'R{j+1}{t}'
  add(col+'Deck',[x,.216,z-.013],[.867,.45,.026],'a2a9ba','Enamel',b=.001,coll=True)
  add(col+'Fold',[x,-.013,z-.026],[.862,.01,.04],'882719','Red',b=.002)
  add(col+'Edge',[x,-.017,z-.009],[.862,.008,.007],'933422',rough=.28)
  for side in (-1,1):
   add(col+'Rivet'+str(side+1),[x+.404*side,-.019,z-.03],[.0048,.003],'bbb7b2',b=.0007,kind='cylinder',a=R(pi/2,'x'),metal=.57)
  add(col+'Flange',[x,.435,z+.041],[.866,.009,.082],'6c6f7e')
for j in range(4):add('Column'+str(j),[-1.307+.872*j,.425,.859],[.024,.033,1.718],'512020',coll=True)
# Four individually identified pads
for j,(x,y,theta) in enumerate([(-.109,.079,.233),(-.020,.084,.103),(.077,.093,-.04),(.189,.077,-.17)]):
 n='Pad'+str(j+1);dim=[.078,.129,.026];body(n,dim,.019,pose([x,y,.643],theta),pose([-.068+j*.079,.068,1.013],.003))
 add(n+'Foam',[0,0,.001],[.078,.129,.024],'ddd942','Foam',.93,.003,base=n)
 add(n+'Scrub',[0,0,-.011],[.0778,.1288,.004],'606130',b=.001,base=n)
 hit(n,[0,0,0],dim)
# Sheet stacks
for j,(x,y,num) in enumerate([(-.299,.116,5),(-.300,.334,12)]):
 for h in range(num):add(f'Cloth{j}_{h}',[x+.003*sin(3*h),y,1.005+h*.009],[.212,.197,.010],'626775','Microfiber',.94,.003,a=.03*sin(8*h))
 hit('Room',[x,y,1+num*.0045],[.215,.201,.009*num])
# Multi-part wheeled steel tray with turned lip and label
base=np.array([.508,.17,1.]);turn=R(-.228)
def tray(n,p,d,c,**kw):add('Tray'+n,base+turn@p,d,c,a=turn@kw.pop('rot',np.eye(3)),**kw)
tray('Frame',[0,0,.061],[.254,.192,.031],'562d24',b=.01)
for j in range(4):
 x=.104*(-1)**j;y=.084*(-1)**(j//2)
 tray('Wheel'+str(j),[x,y,.024],[.024,.031],'191c28',kind='cylinder',rot=R(pi/2,'x'))
 tray('Pin'+str(j),[x,y-.016,.024],[.004,.003],'71737b',kind='cylinder',rot=R(pi/2,'x'))
tray('Pan',[0,0,.089],[.296,.206,.01],'85827c',b=.004,metal=.68,rough=.28)
tray('PanInside',[0,0,.095],[.278,.187,.003],'484545',b=.001,metal=.37)
for j in range(4):tray('Lip'+str(j),[.145*cos(pi*.5*j),.1*sin(pi*.5*j),.102],[.006,.203 if j%2==0 else .295,.019],'b1aba6',b=.003,metal=.48,rot=R(pi*.5*j))
tray('Sticker',[.04,-.05,.098],[.039,.021,.001],'cea569')
hit('Room',base+[0,0,.057],[.30,.205,.114],turn)
# Rounded plastic organisers, layer rims, perforation and logo atlases from separate material patches
def tub(tag,x,w,y,z,h,c,quad=None):
 n='Tub'+str(tag);im=''
 if quad:
  im=n+'Print';warp(im,212,quad,240,106,blur=.6)
 add(n,[x,y+.127,z+h*.5],[w,.254,h],c,im,.4,min(.024,h*.27),face='-y')
 add(n+'Rim',[x,y+.127,z+h-.003],[w+.012,.267,.008],c,b=.003)
 return z+h
a=tub(0,-.155,.256,.016,1.316,.102,'c0908f',[[164,112],[415,117],[401,188],[207,188]])
tub(1,-.162,.25,.034,a,.118,'87a7a0',[[137,0],[400,0],[391,89],[166,82]])
a=1.316
for j,(c,quad) in enumerate([('d1c7aa',[[449,153],[577,149],[564,190],[466,191]]),('797da0',[[449,89],[568,87],[561,130],[464,133]]),('9d9685',[[443,40],[561,39],[558,77],[460,76]])]):
 a=tub(j+2,.061,.154,.018+.016*j,a,.060,c,quad)
a=tub(5,.284,.26,.04,1.316,.10,'ccc7ae',[[609,132],[815,131],[782,196],[634,197]])
for j,c in enumerate(['d0afa8','928fbd','a3c1b9','aed0c4','c49fa6']):a=tub(6+j,.284,.261,.04,a,.019,c)
for j,c in enumerate(['859c9c','343e88','818085']):tub(12+j,[-.407,.532,.758][j],.207,.053,1.316,.123,c)
hit('Room',[.093,.154,1.41],[1.25,.291,.208])
# Rolls, boxed goods, small packs and cleaning supplies
for j in range(4):
 for h in range(4 if j==0 else 2):
  cap='Roll'+str(j)+'_'+str(h)
  add(cap,[-.552-(j%2)*.132,.131+(j//2)*.167,1.034+.067*h],[.066,.065],['969699','874c7b','8e919b','895234'][h],rough=.34,kind='cylinder')
  add(cap+'Inner',[-.525-(j%2)*.132,.11+(j//2)*.167,1.067+.067*h],[.034,.003],'474654',kind='cylinder')
hit('Room',[-.592,.192,1.136],[.265,.322,.272])
for j in range(7):add('Pads'+str(j),[.735,.256,1.016+j*.032],[.167,.207,.032],['6f9141','c34465','8b2e4a'][j%3],b=.012,a=.11)
add('Carton',[.945,.203,1.088],[.18,.3,.176],'66666c',coll=True)
for j in range(6):
 add('SoftWrap'+str(j),[-.565,.139,.653+j*.038],[.242,.238,.049],['8b826c','797165','8e959b'][j%3],b=.021,a=.044*j)
 add('PinkLoop'+str(j),[.439-.048*(j%2),.096+.04*j,.668+.02*j],[.063,.021],['ca7c8e','924c71'][j%2],kind='torus',a=R(j*.36,'x'))
for j in range(11):
 add('Marker'+str(j),[.615+.019*j,.167,.673+.004*(j%3)],[.009,.216],['ddd199','a54b67','53502e','9cab43','191b26'][j%5],kind='cylinder',a=R(.16*sin(j))@R(pi/2,'x'))
for j in range(2):add('CardWall'+str(j),[.575+.247*j,.158,.69],[.01,.302,.12],'817057',coll=True)
add('Cell',[.70,.153,.644],[.25,.304,.021],'695945',coll=True)
for j in range(6):
 add('Pot'+str(j),[-.676+.286*j,.105,.490],[.105,.108],['665769','807348','903526','964630','27529d','a15675'][j],kind='cylinder',b=.009)
 add('PotLip'+str(j),[-.676+.286*j,.177,.474],[.108,.008],'7e6669',kind='torus')
 add('Stock'+str(j),[-.69+.291*j,.14,.319],[.257,.236,.146],['585973','847d54','954032','446089'][j%4],b=.012)
# Cold-rolled cylinders, folded multipacks, hanging blister packs and marked cartons
for j in range(3):
 add('Can'+str(j),[-.457-.076*j,.321,1.121],[.047,.242],'626472',kind='cylinder',metal=.7,rough=.26)
for j in range(8):
 add('Bag'+str(j),[-.793+.117*(j%2),.115,1.035+.057*(j//2)],[.114,.196,.061],'949080' if j%3 else '9f9f9e',b=.025,a=.27*sin(j))
 add('Stack'+str(j),[-.807+.116*(j%2),.122,.666+.058*(j//2)],[.115,.212,.059],'9a9a9b',b=.027,a=.093*j)
for j in range(6):
 add('Pack'+str(j),[-.802+.24*j,.083,.308],[.194,.12,.119],['9a4247','518752','8789a0','c57f43','6893ab','9caa8e'][j],b=.021)
 add('Label'+str(j),[-.802+.24*j,.021,.303],[.125,.004,.048],'b8ac99',b=.001)
for j in range(2):
 add('Bottle'+str(j),[-.506-.068*j,.067,1.40],[.037,.168],'bfc1ce',b=.008,kind='cylinder')
add('FloorBox',[1.10,-.14,.17],[.621,.39,.34],'645048',b=.009,coll=True)
for j in range(3):
 add('Dish'+str(j),[.94,-.19,.358+.029*j],[.146,.022],'b99bad',kind='cylinder')
 add('FlangePlate'+str(j),[.94,-.19,.371+.029*j],[.146,.009],'c3b9c2',kind='torus')
for t in p['shapes']:
 if t['name'].startswith('Tray') and 'Wheel' not in t['name']:t['rough']=.36
 if t['name'].startswith('R') and t['name'].endswith('Deck'):t['fill']=.46
 if t['name'].startswith('Pad'):t['fill']=.54
 if t['name'].startswith('Stock'):t['xyz'][1]=.235
 if t['name'].startswith('Pot'):t['xyz'][1]=.119
 if t['name'].startswith('SoftWrap'):t['xyz'][1]=.13
# Sample small product label areas, use only on assigned product faces.
warp('StoreBox',212,[[865,322],[933,336],[921,365],[873,366]],150,96)
warp('Foil',0,[[121,431],[255,399],[218,455],[112,472]],186,91)
warp('RollMark',212,[[86,370],[146,353],[152,372],[109,385]],195,88)
warp('Bags',0,[[5,209],[81,209],[94,255],[2,258]],143,103)
for t in p['shapes']:
 if t['name']=='Carton':t.update(skin='StoreBox',face='-y')
 if t['name'].startswith('SoftWrap'):t.update(skin='Foil')
 if t['name'].startswith('Bag'):t.update(skin='Bags')
 if t['name']=='Roll0_1':add('MarkPlate',[-.555,.065,1.102],[.108,.009,.055],'764564','RollMark',face='-y',b=.003)
for j in range(4):
 add('Scour'+str(j),[.783,.121,1.016+j*.032],[.139,.165,.032],['8c4027','d63160','6f9231','ba3154'][j],b=.014,a=-.14)
 add('HalfPack'+str(j),[.594+.048*j,.109,.686],[.021,.193,.022],['464251','813350','75a447','e6b34a'][j],b=.007,a=.073*j)
# New development pass, use only the training camera coordinates.
# Small dark seams, rim turned up and foil stripe highlights.
warp('Grad',177,[[746,446],[833,415],[902,513],[810,538]],256,196)
warp('Strip',177,[[23,286],[124,252],[148,288],[48,314]],180,76)
warp('Stamps',177,[[806,314],[884,330],[875,366],[793,350]],154,96)
warp('Carbon',177,[[250,265],[344,256],[354,335],[242,352]],188,140)
warp('Packing',0,[[757,383],[806,386],[823,482],[781,492]],104,234)
warp('Lid',212,[[697,122],[788,120],[791,196],[693,196]],106,94)
for o in p['shapes']:
 n=o['name']
 if n.startswith('Tray') and 'Wheel' in n:o['color']='13141b'
 if n=='TrayPanInside':o.update(skin='Stamps',face='+z',fill=.23)
 if n.startswith('PinkLoop'):o.update(color='be749d')
 if n=='Cell':o.update(skin='Grad',face='+z')
 if n.startswith('Stock'):o['xyz'][1]=.249
 if n.startswith('Roll'):o['fill']=.29
 if n.startswith('Cloth1'):o['color']='575b6a'
 if n.startswith('Stool'):o['fill']=.3
 if n.startswith('Back'):o['color']='625e66'
 if n.startswith('Tub')and 'Rim'not in n:o['bevel']=min(.026,o['size'][2]*.4)
 if n=='MarkPlate':o['xyz'][1]=.055
 if n.startswith('Pot'):o['xyz'][1]=.139
 if n.startswith('Pad')and n.endswith('Foam'):o['fill']=.467
 if n.startswith('CardWall'):o['size'][2]=.145
 if n.startswith('R')and n.endswith('Edge'):o['size'][2]=.009
 if n.startswith('R')and n.endswith('Deck'):o.update(fill=.40)
 if n.startswith('Marker'):o['xyz'][1]=.153
 if n.startswith('Tub12')and 'Rim' not in n:o.update(skin='Tub1Print',face='-y',fill=.27)
 if n=='Tub13':o.update(skin='Lid',face='-y',fill=.15)
add('TrayPrice',[.538,.092,1.101],[.046,.027,.002],'dfb870',a=-.27)
add('PaperLabel',[-.552,.064,1.233],[.103,.007,.044],'966147','Strip',face='-y')
add('Bundled',[-.30,.224,1.062],[.214,.004,.108],'404458','Carbon',face='-y')
for j in range(4):
 add('BagLabel'+str(j),[-.782+j*.069,.015,1.083],[.060,.012,.083],'6a7689','Bags',face='-y',b=.006,a=R(-.32,'y'))
 add('RollLid'+str(j),[-.787+j*.094,.099,.809],[.059,.022],'858291',kind='cylinder',metal=.26)
 add('Crate'+str(j),[-.652+j*.38,.112,.141],[.32,.319,.208],['533324','754936','4e2223','3d3440'][j])
for j in range(8):
 add('Coil'+str(j),[-.691+.053*(j%3),.059,.689+.047*(j//3)],[.037,.011],'a6a49f',kind='torus',a=R(1.1,'x'))
 add('Tool'+str(j),[.622+.025*j,.13,.707+.009*sin(j)],[.013,.189],['353447','3c5b2e','944334','e5e59d'][j%4],kind='cylinder',a=R(-.3+.096*j)@R(pi/2,'x'))
add('SpareBox',[.981,.121,.738],[.277,.25,.21],'76624f',b=.006)
add('Pouch',[.989,.093,.87],[.235,.155,.126],'564139',b=.034)
add('WhiteStack',[-.555,.138,1.389],[.139,.234,.145],'bec0c9',b=.027)
for j in range(4):
 add('Plastic'+str(j),[.565,.174,1.443+.024*j],[.218,.218,.031],['9190a9','ada6a4','c6c1b5','77919a'][j],b=.015)
add('Stain',[.263,.062,.6301],[.008,.0002],'7b7973',kind='cylinder')
light([-.28,-.817,2.14],1.05,7.8,[0,.214,1.2],[.91,.94,1])
light([.53,-.542,1.326],.67,1.46,[0,.21,.85],[.93,.968,1])
done()

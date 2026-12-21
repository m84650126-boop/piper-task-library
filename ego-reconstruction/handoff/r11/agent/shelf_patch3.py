"""将实心色片改为有孔叠圈，重建灰叠的柔性层边和浅绳、左缘系绳包与右上半透膜。增加白卷、工具、开口破箱、带孔柄及相邻圆器，重铺包装印刷和镜面盘反射。"""
from woven import *
def sheet(tag,grid,c,tex='',thick=.002,**kw):
 Y,X=grid.shape[:2];v,u=np.mgrid[0:Y,0:X];F=[]
 for j in range(Y-1):
  for i in range(X-1):
   s=i+X*j;F.extend([[s,s+1,s+X+1],[s,s+X+1,s+X]])
 V=grid.reshape(-1,3).copy();orig=V.mean(0);V-=orig
 add(tag,orig,[.15,.15],c,tex,b=0,kind='sheet',V=V,V2=V,F=F,UV=np.c_[u.ravel()/(X-1),v.ravel()/(Y-1)],thick=thick,**kw)
def bundle(tag,cen,size,c,tex='',wiggle=.08,**kw):
 v,u=np.mgrid[-1:1:17j,0:2*pi:43j]
 r=(1-v**4)**.235*(1+wiggle*(.35*np.sin(u*13+v*6)+.55*np.sin(7*u-4*v)+.4*np.sin(4*u+v*6)))
 V=cen+np.stack([np.cos(u)*r,np.sin(u)*r,v+.05*np.cos(4*u)*r],2)*(np.array(size)/2)
 sheet(tag,V,c,tex,.0005,**kw)
def apply(p,review):
 o=inventory()
 missing={t['item']:t for t in review['issues']}
 assert {'P','AG','V','BB','BC','I'}<=missing.keys()
 # Rear gray stack. Wavy cuts have a different radius and a slightly offset front edge on every ply.
 remove('Cloth1_','Thread')
 for j in range(13):
  v,u=np.mgrid[-1:1:12j,-1:1:25j]
  x=-.274+.097*u+.003*sin(6*j)+.003*np.sin(v*4+j)
  y=.331+.103*v+.004*np.sin(u*5+j*7)+.005*sin(j*9)
  z=1.004+j*.0107+.002*np.sin(u*4+j*.28)+.0023*np.cos(v*6-2*u)+.0015*sin(7*j)+(.0027+.004*j/12)*u*u
  sheet('FoldedSilver'+str(j),np.stack([x,y,z],2),'6f7079','WireWeave' if j==12 else 'Microfiber',thick=.0086,fill=.39,rough=.76)
  cord('Binding'+str(j)+'x',np.c_[x[0,::4],y[0,::4]-.001,z[0,::4]-.004],.00166,['77797d','555a63','878d93','505660'][j%4],fill=.39)
 for j in range(2):
  cord('PaleArc'+str(j)+'x',[[-.273+.088*cos(t),.318+.075*sin(t),1.142+.006*j+.005*sin(3*t+j)+.011*cos(t)]for t in np.linspace(0,2*pi,21)],.0017,'adaeb1',fill=.65)
 # Compress the left printed stack, move the wraps with the cylindrical body.
 for j in range(4):
  a=o['Roll0_'+str(j)]
  a['size'][1]=.054;a['xyz'][0]+=.021;a['xyz'][2]=1.027+.055*j
  a.update(color='7f8082',rough=.16,metal=.67,fill=.36)
  b=o['Roll0_'+str(j)+'Inner'];b['xyz']=np.array(a['xyz'])+[0,0,.028]
  if j in (1,3):
   b=o['CanPrint'+str(j)];b['xyz']=a['xyz'];b.update(fill=.9)
  add('SpunLip'+str(j),np.array(a['xyz'])+[0,0,.025],[.065,.0017],'acadb0',kind='torus',rough=.21,metal=.5,fill=.68)
 for j in range(3):
  o['Can'+str(j)].update(rough=.18,color='90949c',metal=.65,fill=.41)
 # Soft textile parcel with string, next to solid red/white roll
 remove('PackedGreige','Binder','CottonPack','RedWrap','Seal','Sack','PacketPrint','ParcelLip')
 bundle('WhitePack',[-.491,.03,1.045],[.129,.162,.09],'a5a7ad',fill=.61,rough=.36)
 add('WhiteTie',[-.483,.027,1.09],[.032,.111,.0025],'a1392d',a=-.25,b=.001,fill=.65)
 add('MidStripe',[-.483,.027,1.092],[.007,.111,.0025],'d5b7a4',a=-.25,b=.001,fill=.64)
 for j in range(3):add('SealDot'+str(j),[-.460+.006*j,.001+.019*j,1.089],[.0033,.002],'414047',kind='cylinder')
 bundle('SoftTie',[-.571,.009,1.088],[.119,.168,.162],'7a765a',wiggle=.18,fill=.52,rough=.9)
 for j in [0,1]:
  cord('LoopTwine'+str(j)+'x',[[-.574+.054*cos(t),.005+.092*sin(t),1.094+j*.038+.021*cos(2*t+.6*j)]for t in np.linspace(0,pi*2,20)],.0033,'bbb7a1',fill=.65)
 # Three to five loose round pads with hollow centres and offset cord bindings.
 remove('Pads')
 for j in range(5):
  c=['ad2953','57b535','ac244d','60b43c','ad2049'][j]
  pt=[.814+.005*sin(j*5),.197+.005*cos(j),1.013+.023*j]
  add('RoundPad'+str(j),pt,[.063,.0125],c,kind='torus',a=R(.062*sin(j*3),'x'),rough=.81,fill=.63)
  add('RoundPadHem'+str(j),np.array(pt)+[0,0,.002],[.077,.0032],c,kind='torus',a=R(.062*sin(j*3),'x'),fill=.59)
  add('BlackTab'+str(j),np.array(pt)+[-.026,-.072,.002],[.026,.014,.008],'212125',a=-.36,b=.003)
 # Stamped, slightly uneven silver tray rim with two labels.
 remove('FinePrint','RearLink')
 for j in range(4):
  v=o['TrayLip'+str(j)];v.update(color='777677',metal=.82,rough=.09,fill=.42)
  x,y,z=v['xyz'];q=v['size'][1]
  for h in range(3):
   add('Shine'+str(j)+'x'+str(h),np.array([x,y,z])+v['R']@np.array([.003,(-.32+.27*h)*q,.005]),[.0018,.017+.026*sin(h+1)**2,.007],['d0cec7','6e6e61','efeee4'][h],a=v['R'],rough=.083,b=.0008,fill=.64)
 o['Sticker0'].update(size=[.044,.025,.001],xyz=[.531,.112,1.0974],color='eeeeea')
 o['Sticker1'].update(size=[.052,.022,.001],xyz=[.497,.152,1.0974],color='a47d31')
 for j in range(7):add('Serial'+str(j),[.519+j*.0036,.118-.0018*j,1.0981],[.0014,.015,.0005],'28272a',a=-.46,b=0)
 warp('PanMirror',212,[[657,317],[712,305],[760,327],[704,345]],221,136)
 o['TrayPanInside'].update(skin='PanMirror',metal=.65,rough=.122,fill=.53)
 for t in p['shapes']:
  if t['name'].startswith(('Timber','RearStem')):t['xyz'][2]-=.038
  if t['name'].startswith('R') and t['name'].endswith('Rivet0')or t['name'].endswith('Rivet2'):
   t.update(rough=.18,fill=.76,metal=.72,color='afafae')
  if t['name'].startswith('Column'):t['size']=[.003,.005,1.718];t['xyz'][1]=.436
  if t['name'].startswith('Vent'):
   t['xyz'][0]+=.003*cos(t['xyz'][2]*800)
 # The upper-right translucent parcel and a separate deep-blue perforated basket.
 remove('ClearBins','ClearCap')
 warp('PaleFilm',212,[[890,68],[954,56],[956,120],[854,143]],178,128)
 bundle('ParcelIn',[.661,.18,1.496],[.221,.224,.123],'97989f','PaleFilm',.16,rough=.16,fill=.68)
 bundle('ParcelFilm',[.661,.18,1.49],[.231,.239,.142],'b0bed6',wiggle=.105,rough=.092,glass=.81,fill=.71)
 for j in range(3):
  t=o['Tub'+str(j+2)]
  for l in range(11):
   add('EdgePerforation'+str(j)+'x'+str(l),np.array(t['xyz'])+[.052-.010*l,-.127,-.021],[.0018,.001,.0029],'3e3a42',a=R(.25,'y'),b=.0004)
 # A cluster of tied white cylinders plus slender, partially transparent folded packs.
 remove('WhiteParcel','PrintSeam','CobaltDish','CobaltRim','Ripples','SkinWrap','FlexibleSeam','SoftWrap','Crimp')
 for j in range(6):
  x=-.809+.107*(j%2)+.005*sin(j*6);z=.665+j//2*.065
  bundle('WhiteRoll'+str(j),[x,.087,z],[.112,.157,.073],'a9afba',wiggle=.115,rough=.74,fill=.55)
  add('RollBand'+str(j),[x,.095,z],[.043,.004],'454758',kind='torus',a=R(.28*(-1)**j)@R(pi/2,'x'))
 add('BowlBlue',[-.777,.131,.836],[.122,.037],'454e73',kind='cylinder')
 add('BowlBlueLip',[-.777,.131,.854],[.12,.008],'bab9be',kind='torus')
 for j in range(5):
  x=-.535+.014*(j/4)+.006*cos(12*j)
  z=.651+j*.039
  a=[(93,654),(111,604),(131,565),(154,541),(163,541)][j]
  u,v=a
  warp('PouchFace'+str(j),212,[[u+13,v-29],[u+86,v-46],[u+76,v-15],[u-4,v+8]],192,84)
  bundle('PouchBody'+str(j),[x,.122,z],[.159,.18,.042],['795b40','8c6747','9e9e99','9e9977','93928a'][j],wiggle=.075,fill=.74)
  b,c=np.mgrid[0:1:13j,-1:1:28j]
  V=np.stack([x+.085*c+.002*np.sin(9*c+b*3),.012+.108*b+.008*c*c+.004*np.cos(19*c+b*4),z-.012+.035*np.sin(1.62*b)+.002*np.cos(13*c+b*4)],2)
  sheet('FlexFoil'+str(j),V,'c6bca1','PouchFace'+str(j),thick=.001,rough=.11,fill=.81)
  sheet('FilmClear'+str(j),V+[0,-.005,.004],'bbc6dc',thick=.0008,rough=.07,glass=.82,fill=.46)
 # Pink and purple textile coils are soft spirals. Keep the passage between carton and folded cloth.
 remove('Curl','VelourFold','FoldEnd')
 for j in range(4):
  v,u=np.mgrid[-1:1:8j,0:1:54j]
  a=u*2.84*pi+1.7;r=.009+.036*u
  col=['d0819c','c17187','a97196','915982'][j]
  X=r*np.cos(a)*1.05+.003*np.sin(7*a+v);Y=.045*v+.002*np.cos(8*a);Z=r*np.sin(a)*.69+.004*np.cos(3*a+v)
  V=np.stack([X,Y,Z],2)@((R(.31)@R(-.36,'x')).T)+[.565-.012*j,.067+.077*j,.677+.023*j]
  sheet('SpiralFabric'+str(j),V,col,thick=.009,rough=.88,fill=.72)
  add('DrapedEnd'+str(j),[.54-.006*j,.063+.074*j,.643+.023*j],[.122,.107,.021],col,a=R(.327)@R(.047*j,'y'),b=.01,fill=.71)
 # Dense stationery and uneven corrugated lip.
 for j in range(12):
  x=.66+.017*j;z=.728+.014*sin(j*2.713)
  t=R(.215*sin(7.61*j))@R(pi/2+.218*sin(2.42*j),'x')
  c=['f1e1dd','202532','acb839','dc5d8d','5b2845','c7beac'][j%6]
  add('Pen'+str(j),[x,.144,z],[.007+.003*sin(j)**2,.191+.043*cos(j*4)],c,kind='cylinder',a=t,rough=.21,fill=.63)
  add('PenTip'+str(j),np.array([x,.144,z])+t@[0,0,.091+.021*cos(j*4)],[.006,.045],['e0e1e7','1e1f26'][j%2],kind='cylinder',a=t)
 remove('Tab','Rip')
 o['PaperSide3'].update(size=[.007,.284,.055],xyz=[1.036,.012,.667])
 o['PaperBase'].update(color='463224',fill=.28)
 for j in range(23):
  y=.01+.0118*j
  add('Torn'+str(j),[.889+.002*cos(13*j),y,.78+.019*sin(.29*j)+.008*cos(j*5)],[.007,.017,.033],'b4a786',b=.0014,a=R(.54*cos(37*j),'x'),fill=.63)
 # Transparent bundle row, handle holes and a glossy neighboring cup.
 remove('Bail','Spot','Twist')
 for j in range(3):
  bundle('PlasticFoil'+str(j),[-.348+j*.052,.003,.472],[.073,.067,.071],'b2c1e5',rough=.06,glass=.77,fill=.73)
  for h in range(5):
   c=['6374bf','9591b4','bebcb5','327eb8','7fb950'][(j*3+h)%5]
   add(f'Fragment{j}x{h}',[-.367+.05*j+.009*h,-.017,.473+.009*sin(j+h*4)],[.016,.018,.027],c,a=R(.46*cos(j*2+h),'y'),b=.006,rough=.15,fill=.69)
 for j in range(4):
  a=o['Basin'+str(j)];pt=np.array(a['xyz']);c=a['color']
  tube('GripStem'+str(j),pt+[-.02,-.061,.061],pt+[-.022,-.092,.05],.012,c,rough=.25)
  add('GripEye'+str(j),pt+[-.021,-.104,.045],[.016,.0068],c,kind='torus',a=R(.54,'x'),rough=.18,fill=.81)
  cord('Specular'+str(j)+'x',[pt+[.061*cos(h),.061*sin(h),.070] for h in np.linspace(.34,1.08,6)],.0024,'dddacd',fill=.66)
 add('CupNeighbor',[.076,.116,.474],[.047,.068],'a86c51',kind='cylinder',rough=.12)
 add('CupNeighborLip',[.076,.116,.508],[.046,.005],'d3986e',kind='torus')
 add('CupNeighborInside',[.076,.116,.509],[.041,.001],'382421',kind='cylinder')
 # Bring smaller printed edges inside their observed shelf divisions.
 for j in range(6):
  add('LowerStack'+str(j),[-.19+.085*j,.093,.33],[.073,.089,.108],['797052','3e467e','bab8a2','718e84','251d20','58859a'][j],b=.008,fill=.7)
 for tag in ['Dish0','Dish1','DishRim0','DishRim1']:
  o[tag]['xyz'][0]+=.053
 warp('FloorPrint',212,[[949,667],[942,711],[901,698],[883,660]],216,168)
 add('FloorRing',[.861,-.171,.403],[.118,.004],'c6b5b9',kind='torus',rough=.22)
 o['WhiteDisk']['size'][0]=.045
 for h in range(3):
  bundle('FloorAccessory'+str(h),[.74+.049*h,-.103,.389],[.051,.123,.031],['6f6a83','898799','c7b5b1'][h],rough=.29,fill=.58)
 assert all(t['name'].isidentifier()for t in p['shapes'])
 for v in p['shapes']:
  if v['name'].startswith('PouchFace'):assert v['xyz'][2]>.6
  if v['name'].startswith('FilmClear'):assert v['xyz'][2]>.6
  if v['name'].startswith('SteelGleam'):v['fill']=.88
  if v['name'].startswith('RearStem'):v['xyz'][2]-=.015
 p['repair3']=dict(issued_by=review['score_seal'],target=[i for i,v in missing.items()if v['dim']in('E','M')])

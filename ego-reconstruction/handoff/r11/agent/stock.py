from woven import *
def fix_stock(n):
 o=inventory()
 # Rolled white packet in front of the tins. A sealed edge and two pleats turn down over the printed face.
 add('CottonPack',[-.521,.033,1.035],[.127,.119,.069],'99999f',b=.036,a=-.31)
 a=surf('RedWrap',0,[(44,303),(67,287),(100,278),(139,273),(163,289)],[(63,331),(94,329),(127,315),(159,303),(168,293)],[[1.075,1.078,1.071],[1.054,1.059,1.062]],axis=2,curve=.007,fold=.003,thick=.008,rough=.29,scale=1.06)
 trim('Seal',a[-1],.0019,'aeafb9')
 add('SackStripe',[-.516,-.025,1.038],[.026,.008,.048],'9d4442',a=R(-.31)@R(-.18,'y'),b=.004)
 add('SackSeal',[-.517,-.029,1.038],[.003,.003,.048],'cab7ae',a=R(-.31)@R(-.18,'y'),b=.001)
 o['Roll0_2'].update(color='9b8574')
 o['Roll0_3'].update(color='603a27')
 o['Roll0_0'].update(color='817e77')
 o['Roll0_1'].update(color='875a75')
 add('ParcelLip',[-.57,-.007,1.014],[.181,.041,.023],'b1b2bc',b=.011,a=.13)
 remove('PaperSeal','PaperLabel','MarkPlate')
 for j in range(4):
  for nm in ['Roll0_'+str(j),'Roll0_'+str(j)+'Inner']:
   o[nm]['xyz'][1]+=.047
 surf('RosePrint',212,[(79,375),(127,368),(168,357),(195,344)],[(92,397),(140,395),(178,378),(199,369)],[[.083,.062,.096],[.082,.066,.096]],curve=.008,fold=.0006,thick=.004,rough=.33,scale=1.13)
 surf('OchrePrint',212,[(42,323),(86,314),(116,300)],[(62,341),(107,339),(143,327)],[[.078,.085,.094],[.061,.056,.094]],curve=.004,fold=.0009,rough=.29,scale=1.17)
 for j in range(2):
  add('PackedGreige'+str(j),[-.669,.041,1.082+.067*j],[.127,.145,.07],'726f54',b=.03,a=-.27+.36*j)
  add('Binder'+str(j),[-.652,.004,1.094+.067*j],[.051,.0037],'b7b599',kind='torus',a=R(-.57,'y'))
 # Narrower rows of packed goods, expose adjacent white rolls and the dark strip over them.
 remove('FoilFront','Films','FoilBand','Wrapped','SoftWrap4','SoftWrap5')
 for j in range(4):
  t=o['SoftWrap'+str(j)];t.update(skin='',color=['786144','bfb69c','797867','80816f'][j],size=[.143,.155,.039],xyz=[-.523,.122,.650+.040*j],bevel=.019,rough=.31)
 for j in range(4):
  a=surf('FlexibleSeam'+str(j),212,[(79+20*j,630-32*j),(142+15*j,612-33*j),(205+12*j,592-29*j)],[(85+20*j,664-33*j),(142+15*j,651-35*j),(200+12*j,625-32*j)],[[.683+.04*j]*2,[.671+.04*j]*2],axis=2,curve=.012,fold=.0033,thick=.007,rough=.16,scale=1.12,fill=.71)
  trim('Crimp'+str(j)+'_',a[-1],.0018,'b2ad9c')
 for j in range(3):
  x=-.691+.01*sin(j)
  add('WhiteParcel'+str(j),[x,.114,.655+.054*j],[.175,.171,.051],'a7acb8',b=.026,a=.07*sin(j),fill=.5)
  add('PrintSeam'+str(j),[x-.014,.112,.655+.054*j],[.032,.198,.056],'525660',b=.013,a=.08*sin(j))
 add('CobaltDish',[-.739,.11,.847],[.144,.022],'405075',kind='cylinder')
 add('CobaltRim',[-.739,.11,.854],[.137,.009],'b9b4ad',kind='torus')
 # Back bundle length and limp thread match the old end view.
 for j in range(12):o['Cloth1_'+str(j)]['size'][0]=.199
 for j in range(5):o['Cloth0_'+str(j)].update(fill=.35)
 for a in de.plan['collision']:
  if np.allclose(a['xyz'],[-.276,.330,1.072]):a['size'][0]=.199
 for v in de.plan['shapes']:
  if v['name'].startswith('Thread'):v.update(color='7d7971',fill=.18);v['size'][0]=.0014
 noise('Microfiber','777b84',[(9,9,4),(61,21,2),(412,442,6)],448,448)
 # A rolled steel lip has long reflections; inside and outside are different finishes.
 remove('TraySticker','TrayPrice','PriceTag','PriceInk')
 for j in range(4):
  lip=o['TrayLip'+str(j)];lip.update(color='83817a',metal=.9,rough=.19,fill=.22)
  add('SteelGleam'+str(j),np.array(lip['xyz'])+[0,0,.0085],[.0027,lip['size'][1],.003],'bfbeb6',a=lip['R'],b=.0011,rough=.135,metal=.81,fill=.42)
 o['TrayPanInside'].update(skin='',color='302921',rough=.213,metal=.6,fill=.19)
 for j in range(2):
  add('Sticker'+str(j),[.52-.026*j,.135+.023*j,1.0973],[.036,.018,.0009],['bbb5aa','7f6339'][j],a=-.468,b=.0003)
 for j in range(7):add('FinePrint'+str(j),[.507+.0037*j,.141-.0018*j,1.0982],[.0013,.012,.0004],'443f42',a=-.468,b=0)
 # Basket fronts retain their rough plastic finish. Resolve both rows of vents and the aged brand mark.
 for j in [0,1,2,3,4,5,12,13]:
  g=o['Tub'+str(j)];x,y,z=g['xyz'];w,d,h=g['size'];y-=d/2
  if j in (0,1,5,12):
   g.update(skin='',fill=.62,color={0:'bd8f92',1:'829d92',5:'c6beab',12:'74908e'}[j])
  if j in [2,3]:
   g.update(skin='',color=['c6baab','8284a9'][j-2])
   ux,vx=[(545,165),(490,105)][j-2]
   warp('Brand'+str(j),212,[[ux-16,vx-6],[ux+12,vx-6],[ux+12,vx+7],[ux-16,vx+7]],87,38)
   add('BasketLogo'+str(j),[x+(.022 if j==2 else -.007),y-.001,z+.002],[.031,.001,.014],'bcb8bb','Brand'+str(j),face='-y',b=0,fill=.6)
  if j in (0,1,2,5,12,13):
   for row in range(2 if j!=2 else 1):
    count=int((w-.042)/.009)
    for h0 in range(count):
     u=(h0-(count-1)/2)*.009
     add(f'Vent{j}_{row}_{h0}',[x+u,y-.0007,z-h*.5+.015+row*.008],[.00215,.0014,.0033+.0038*row],'47404d' if j!=13 else '172354',b=.0007,a=R(.142*sin(u*7),'y'),fill=.27)
  if j==13:g.update(color='243779',fill=.36)
 for j in range(6,11):o['Tub'+str(j)+'Rim']['color']=['c69e9d','8886ae','97afae','99adac','bf9ca9'][j-6]
 # Lower packages, blue and orange handled cups. Preserve measured red rail cross sections.
 for j in range(3):
  o['TieGreen'+str(j)].update(color=['655061','78b948','4d567c'][j],size=[.014,.006,.059])
  o['Blister'+str(j)].update(fill=.75)
 for j in range(4):
  v=o['Bail'+str(j)];v['size']=[.037,.075,.022];v['xyz'][1]-=.014
 for j in range(3):
  v=o['Curl'+str(j)];v['xyz'][0]+=.027
  o['CurlSeam'+str(j)]['xyz'][0]+=.038
  o['FoldEnd'+str(j)]['xyz'][0]+=.038
  o['FoldEnd'+str(j)].update(size=[.101,.139,.021])
  add('VelourFold'+str(j),[v['xyz'][0]-.026,v['xyz'][1]-.028,v['xyz'][2]+.010],[.070,.041,.019],v['color'],b=.009,a=R(-.44)@R(.71,'x'))
 for j in range(9):
  t=o['Stick'+str(j)]
  t['R']=R(-.155+.12*sin(j))@R(pi/2+.105*sin(j*5),'x')
  t['xyz'][1]-=.063;t['xyz'][2]+=.029
  t['color']=['362935','cd7496','bcc42e','101324','b5b6bf'][j%5]
 for j in range(5):
  t=o['ItemPrint'+str(j)];t['xyz'][1]-=.042;t['xyz'][2]+=.033
 # Chipped paper edge.
 for j in range(13):add('Rip'+str(j),[.89,.025+j*.018,.783+.005*sin(j*4)],[.011,.022,.014],'b39a74',a=R(.28*cos(j*4),'x'),b=.001)
 # Real foreground packet, silver crimp and restored printed center on the floor parcel.
 for j in range(2):
  for nm in ['Dish'+str(j),'DishRim'+str(j)]:
   v=o[nm];v['xyz'][0]-=.047;v['xyz'][1]-=.019
 warp('FloorPrint',212,[[894,621],[959,642],[957,727],[920,716]],142,144)
 add('Sachet',[.641,-.175,.386],[.107,.21,.047],'818488',b=.019,a=-.15)
 add('SachetRim',[.634,-.189,.411],[.041,.005],'a9aeb3',kind='torus',a=-.12)
 for j in range(2):
  add('SachetLine'+str(j),[.606+.063*j,-.185,.408],[.006,.17,.012],'353037',a=-.15,b=.002)

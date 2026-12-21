"""按第一轮扣分恢复银灰网纹与层边、两枚斑点、左下黄橙排和白头包装，重新制作金属反射、货盒印刷与托盘标签，调整陈列遮挡。"""
from woven import *
def apply(p,review):
 lost={i['item']:i for i in review['issues']}
 assert review['action']=='revise' and any(q['check']=='材质' for q in review['priorities'])
 o=inventory()
 fixes=[]
 if 'MI1' in lost:
  # Alternating fibers + fine interleaved warp. Use metric-pitch pattern in surface UV.
  v,u=np.mgrid[0:768,0:768]/768
  a=np.sin(2*pi*(u*49+.065*np.cos(2*pi*17*v)))
  b=np.cos(2*pi*(v*40+.043*np.sin(2*pi*49*u)))
  weave=14*b+7*a+9*np.sin(pi*(u*49+v*40))+np.random.default_rng(12).normal(0,3,a.shape)
  texture('WireWeave',np.array([131,121,115])+weave[:,:,None])
  for j in range(5):
   q=o['Cloth0_'+str(j)];q.update(skin='WireWeave',face='+z',rough=.462,metal=.24,fill=.49,bevel=.0016)
   q['xyz'][0]+=.009+.002*sin(j*3);q['xyz'][1]+=.004*cos(j*2)
   for side in [1,-1]:
    add(f'Selvedge{j}_{int(side>0)}',np.array(q['xyz'])+q['R']@[0,side*.095,.0028],[.20,.0024,.0024],'c1c7ce' if j%2 else 'b5b6ba',a=q['R'],b=.0006,rough=.27,metal=.43,fill=.61)
   add('SelvedgeSide'+str(j),np.array(q['xyz'])+q['R']@[.101,0,.0028],[.002,.189,.0023],'9aa4af',a=q['R'],b=.00065,rough=.29,fill=.62)
  for q in p['collision']:
   if np.allclose(q['xyz'],[-.282,.129,1.02]):q['xyz'][0]+=.009
  for j in range(12):
   q=o['Cloth1_'+str(j)];q.update(skin='WireWeave' if j==11 else 'Microfiber',face='+z',color=['686976','6f7882','7e7e84'][j%3],rough=.47,bevel=.002)
   q['xyz'][1]+=.004*cos(j*1.93)
  fixes+=['MI0','MI1','MI2']
 if 'MB2'in lost:
  add('MarkTail',[.328,.010,.63032],[.0038,.012,.00043],'56535b',a=.45,b=.00018)
  add('MarkWorn',[.316,.019,.63032],[.005,.026,.00034],'999586',a=.66,b=.0001,fill=.59)
  fixes+=['MB2']
 if 'MC1'in lost or 'MU0'in lost:
  for t in p['shapes']:
   tag=t['name']
   if tag.startswith('Column'):t['size'][0]=.0046;t['size'][1]=.016
   if tag.startswith('PanelSeam'):t['size'][2]=.0018
   if tag.startswith('R')and tag.endswith('Fold') and tag[2] in '234':
    t.update(skin='Vermilion',metal=.18,rough=.265,fill=.377)
   if tag.startswith('R') and tag.endswith('Deck'):t.update(fill=.393,rough=.48)
   if tag.startswith('Back'):t.update(fill=.41)
   if tag.startswith('R')and tag.endswith('Edge') and tag[2] in '34':t.update(color='ab4533',fill=.48)
  noise('Vermilion','902619',[(4,6,3),(312,14,2.2)],640,60)
  add('Chip',[.155,-.0183,1.302],[.012,.0014,.004],'c09d8a',b=.0005)
  fixes+=['MC1','MU0']
 if 'MF0' in lost:
  o['Porcelain'].update(rough=.182,fill=.456,color='a6adb0',skin='Tile',face='+z')
  noise('Tile','a4acad',[(8,7,3.5),(330,370,1.)])
  light([-.27,1.56,2.55],.87,7.5,[.1,-.59,0],[.83,.93,1])
  fixes+=['MF0']
 if 'MAR0'in lost:
  for j in range(8):
   x=-1.048+.045*j;c=['da9c1d','cfbf3b','827b2b','d1b541','d8741a','e5ca54','d7ce56','dc9b36'][j]
   add('OchreGoods'+str(j),[x,.045,.478],[.041,.10,.079],c,b=.01,rough=.22,fill=.57,a=.15*sin(j*4))
   add('PacketFoil'+str(j),[x,-.006,.483],[.031,.003,.022],'f1d065'if j!=2 else '619338',b=.0015,fill=.68)
  fixes+=['MAR0']
 if 'MAH0' in lost or 'MAG0' in lost or any(t.startswith('MAH')for t in lost):
  # Open corrugated box, matching guide on the support plane
  t=o['FloorBox'];t.update(xyz=[.948,-.14,.162],size=[.819,.397,.324],color='866f49',rough=.78)
  for q in p['collision']:
   if np.allclose(q['xyz'],[1.1,-.14,.17]):q.update(xyz=t['xyz'],size=t['size'])
  add('FloorBoxLip',[.545,-.14,.348],[.014,.397,.053],'917e54',b=.002)
  add('FloorBoxBack',[.945,.05,.349],[.801,.011,.060],'745f3d',b=.002)
  add('FloorBoxInlay',[.945,-.141,.335],[.782,.372,.022],'776446',b=.002)
  for tag in ('Sachet','SachetLine0','SachetLine1','SachetRim'):
   o[tag]['xyz'][0]-=.039;o[tag]['xyz'][2]-=.015
  o['Sachet'].update(color='898b8a',rough=.16,fill=.63)
  add('WhiteDisk',[.599,-.131,.415],[.038,.025],'ebe9e0',kind='cylinder',rough=.29,fill=.88)
  add('DiskOuter',[.599,-.131,.428],[.034,.004],'c0bfc3',kind='torus',rough=.21)
  add('DiskHandle',[.606,-.205,.406],[.028,.104,.02],'2a2830',b=.006,a=-.18)
  add('Film',[.607,-.176,.407],[.125,.235,.016],'c6cae1',glass=.92,b=.008,rough=.09,a=-.15)
  for j in range(5):
   add('FilmGlint'+str(j),[.565+j*.023,-.173,.424],[.00083,.081+.027*cos(j),.002],'c0c1c7',a=-.21+.076*cos(j*4),fill=.63,b=.0008)
  fixes+=['MAH0','MAG0']
 if any(i.startswith('MN')for i in lost):
  # Machine polished pan with dark brushed centre and a distinct label.
  v,u=np.mgrid[0:256,0:384]/256
  grad=9*np.cos(4*u-7*v)+41*np.exp(-((v+u*.24-.86)/.22)**2)+7*np.cos(8*u+v)
  texture('Brushed',np.array([43,48,50])+grad[:,:,None])
  o['TrayPanInside'].update(skin='Brushed',face='+z',rough=.16,metal=.65,fill=.49)
  o['Sticker0'].update(color='dedfce',fill=.83);o['Sticker1'].update(color='c5a05a',fill=.84)
  for j in range(4):
   t=o['TrayLip'+str(j)];t.update(rough=.116,metal=.89,fill=.55,color='999794')
   o['SteelGleam'+str(j)].update(fill=.77,color='c6c7c3')
   o['TrayPin'+str(j)].update(color='b3b0a1',fill=.72)
  tube('RearLink',[.529,.253,1.107],[.640,.32,1.161],.007,'292429',metal=.54)
  fixes+=['MN3']
 # Printed goods. Use the same four corners for front and side registration in the development view.
 if 'MQ0'in lost or 'MT0'in lost:
  warp('Device',212,[[886,308],[953,321],[937,375],[863,350]],194,140)
  o['PrintedSide'].update(skin='Device',face='-x',fill=.72)
  o['Carton'].update(skin='Device',fill=.7,color='bcbdbb')
  for j in range(3):add('Booklet'+str(j),[.965,.15,1.175+.009*j],[.206,.249,.0085],['888f93','babaae','899b2c'][j],b=.002,a=-.06+.07*j,fill=.59)
  for j in range(7):
   o['Pads'+str(j)].update(color=['a72149','6bc44c','b5245a','af1c55','66bf50','aa2148','b92a50'][j],fill=.57)
   o['Pads'+str(j)]['xyz'][0]+=.018+.004*sin(5*j)
  add('CartonBorder',[.865,.11,1.082],[.003,.146,.133],'b4b0a8',b=.0015,fill=.63)
  add('CartonGraphic',[.862,.11,1.082],[.003,.143,.129],'a9a79f','Device',face='-x',b=.001,fill=.8)
  fixes+=['MQ0','MT0']
 # Vary the transparency of the nested stack and perforations.
 remove('Slot','BlueHole')
 for tag in list(o):
  if tag.startswith('Vent13_'):o[tag]['R']=R(-.39,'y')
 for j in range(4):
  t=o['ClearBins'+str(j)]
  t.update(glass=.22,rough=.13,color=['647594','969f88','bcc0b1','a4abc3'][j],fill=.76)
  add('ClearCap'+str(j),np.array(t['xyz'])+[0,0,.012],[.206,.209,.006],'aaaebd',glass=.37,rough=.2,b=.002)
 for j in range(2):
  for h in range(13):add(f'BlueHole{h}_{j}',[.542+.014*h+j*.006,.051,1.353+.032*j],[ .0028,.005],'191d36',kind='cylinder',b=.0007,a=R(pi/2,'x'))
 for j in range(3):
  t=o['Blister'+str(j)]
  t.update(skin='',color=['2b4465','9ab628','395880'][j],rough=.21,fill=.77)
  o['Clear'+str(j)]['glass']=.68
  for a in range(3):
   add(f'Twist{j}_{a}',[-.372+.05*j+.013*a,-.015,.471+.013*a],[.013,.008,.026],['3954a3','7cb542','918aa4','8c303a'][(j+a)%4],a=R(.26*sin(j+a),'y'),b=.003,rough=.16,fill=.84)
 for j in range(4):
  t=o['Basin'+str(j)];t.update(rough=.122,fill=.51)
  o['Glaze'+str(j)].update(fill=.72)
  add('Spot'+str(j),np.array(t['xyz'])+[-.022,-.068,.070],[.007,.003,.019],'ddd8cb',b=.0015,rough=.11,fill=.85)
 for j in range(4):
  t=o['SoftWrap'+str(j)];t.update(color=['826045','916f4c','b4aa8c','838572'][j],fill=.72)
  add('SkinWrap'+str(j),np.array(t['xyz'])+[0,-.026,.009],[.149,.166,.039],'b4bbcd',glass=.86,rough=.09,b=.017,a=-.057+.06*sin(j*2))
  for a in range(2):
   add(f'Ripples{j}_{a}',[-.533,.006,.65+.04*j+.010*a],[.137,.002,.0013],'b5b4b3',b=.0006,rough=.19,a=R(.049*sin(j*3+a),'y'),fill=.76)
 # Turn the tins' printed foil around the curved wall.
 remove('RosePrint','OchrePrint')
 for j in [0,1,2,3]:
  t=o['Roll0_'+str(j)]
  t['xyz'][0]+=.039;t['xyz'][1]-=.031
  o['Roll0_'+str(j)+'Inner']['xyz'][:2]=t['xyz'][:2]
  t.update(color='a7a7a5',metal=.61,rough=.205,fill=.31)
  if j in (1,3):
   tex=['RoseInk','CopperInk'][j==3]
   quad=[[86,380],[163,359],[179,380],[104,395]] if j==1 else [[60,322],[117,300],[134,323],[74,340]]
   warp(tex,212,quad,208,57)
   V=[];F=[];UV=[]
   for v in range(2):
    for h in range(41):
     a=(h-20)*.072;V.append([.0666*sin(a),-.0666*cos(a),.055*(v-.5)]);UV.append([h/40,v])
     if v and h:F.append([h-1,h,41+h,40+h])
   add('CanPrint'+str(j),t['xyz'],[.17,.055],'986177',tex,.31,0,kind='sheet',V=V,V2=V,F=F,UV=UV,thick=.0007,fill=.77)
 for tag in ('RedWrap','SackSeal','SackStripe','CottonPack','ParcelLip'):
  o[tag]['xyz'][0]+=.011
 for j in range(3):
  add('PacketPrint'+str(j),[-.465,-.008+j*.009,1.086],[.005,.004,.002],'373738',rough=.42,a=.13)
 assert all(t['name'].isidentifier() for t in p['shapes'])
 p['corrections']=dict(previous=review['score_seal'],responded=sorted(set(fixes)&set(lost)),material_checks=[s for s,t in lost.items() if t['dim']=='M'])

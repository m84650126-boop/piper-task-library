from common import *
import sys
stage=sys.argv[1];d=D/stage;spec=read(d/'spec.json');fit=read(E/'fit.json');f=read(E/'detail_fusion.json')['surfaces']
pp=read(d/'physics.json');tests=read(d/'tests.json')['nominal'];cards=[]
labels=['正面人像，远端靠墙','人像，侧墙角，最后搬走','纵向 JUICE 与条码','营养信息面朝上，手遮瓶盖','中文印刷，盖端局部被手挡','底部条码可见，横向','立放，标签文字，开头左侧','立放，首轮手持，邻近 B04','早期被前臂遮挡，104 帧才清楚','画边，110 帧校验','画外，110 帧定位，261 帧原位已空']
for j,k in enumerate(spec['poses']['start']):
 plane='return' if j>8 else 'stone'
 cards.append(dict(id=k,visual_evidence=labels[j],height_m=spec['height'],diameter_m=spec['radius']*2,geometry='shared fitted vessel of revolution, grooved cap integrated in the rigid body, three-cylinder proxy',appearance='red printed wrap, dark neck, white ribbed closure. base polymer and fill unknown. common cap print sampled from B04. Unobserved wrap uses red base.',support=plane,coverage=f[k],under=f[plane]['footprints'][k],poses={s:g[k] for s,g in spec['poses'].items()},training={s:fit['objects'][s+'_'+k] for s in ['start','end']},physics=pp,tests={s:a[k] for s,a in tests.items()},confidence='low start, no accepted SAM mask, cap ray adjustment' if k=='B09' else 'see view-specific support; pose index across arrangements, no unique persistent identity'))
if stage in ['surface','sim']:
 for card in cards:
  card['surface_overlay']=read(E/'surface_layers.json')['overlay'][card['id']]
  card['coverage_note']='coverage describes base UV before overlays. See surface_layers.npz for additional samples. Overlap is possible.'
save(d/'assets.json',cards)
save(d/'environment.json',dict(frame='metres, right handed, z up. Working plane at 0. Global translation and floor height unverified.',surfaces={k:v for k,v in f.items() if not k.startswith('B')},materials='shallow stone-like countertop, glossy grey tile, warm local wood grain, brushed trim, panel group. Visual estimates.',layers='no clearly identifiable cloth or flexible mat. Coating, construction, wall thickness and unseen cabinet faces unknown.',supports='bottle -> two worktop sections -> inferred base cabinets -> assumed floor. leaning board fixed. Only bottle contact simulated as dynamic.',contact=pp,deformation='rigid only, no crushing or fluid slosh',constraints=[o['name'] for o in spec['room'] if o['collide']],exclusions='operator, exterior and structural back faces, controls as movable joints, camera carrier and robot excluded. Board treated as stationary support boundary. Pane and switches visual only.',verification='nominal rest and forced lift on both arrangements, see tests.json. Require scales, slide test, finger slip tests, eye-to-base and dual-arm collision check before demonstrations.'))

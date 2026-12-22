"""Evaluate a second bounded session patch, tie every test to the active 3D revision."""
from repair import *
from contact_repair import run
def finish(v,probe):
 d=P('probes')/probe
 resume(v)
 for file in ['state.json','physics.usdc','traces.npz']:shutil.copyfile(d/file,file)
 s=read('state.json')
 assert sha('world.json')==s['world'] and sha('physics.usdc')==s['usd'] and sha('traces.npz')==s['trace']
 P('active.txt').write_text(v)
def fixprint(a):
 # Parametric seam and two exemplar fields, limited to the damaged region.
 src=cv2.imread(a['file']);h,w=src.shape[:2];y,x=np.indices((h,w));u=x/w;v=y/h
 seam=.379+.199*v
 t=src.copy()
 mask=(v>.099)&(u>.324)&(u<.902)&((v>.44)|(u<.62))&(abs(u-seam)<.12+v*.28)
 front=u<seam
 sx=np.where(front,.073+u%0.22,.842+.095*(u*6%1))
 sy=np.where(front,v*.51+.038,.191+v*.212)
 rgb=src[(sy*h).astype(int),(sx*w).astype(int)].astype(float)
 rgb*=np.where(front,.994+.06*v,.8+.2*v)[:,:,None]
 rgb[np.abs(u-seam)<.002]=[92,157,184]
 weight=cv2.GaussianBlur(mask.astype('float32'),(0,0),7)[:,:,None]
 t=np.clip(rgb*weight+t*(1-weight),0,255).astype('uint8')
 dst=P('textures/v2_print.png');cv2.imwrite(str(dst),t)
 diff=np.any(t!=cv2.imread('textures/print.png'),axis=2)
 cv2.imwrite(str(dst.with_suffix('.edited.png')),diff.astype('uint8')*255)
 a.update(file=str(dst),sha256=sha(dst),reconstructed_pixels=int(diff.sum()),edited_mask=str(dst.with_suffix('.edited.png')))
def evaluate(old,v,p):
 b=freeze(old);resume(old);plan=read('plan.json');assert b['world']==plan['parent']and b['mesh']==p['parent']
 assert set(p)<=set('parent evidence action colors roughness factor'.split())and p['evidence']
 assert plan['selected'] and not path(v).exists() and not P('selection.json').exists()
 probe=plan['selected'];d=P('probes')/probe
 w=read(d/'world.json');prior=read('world.json');assert prior['contacts']==w['contacts']
 a=stats(old);cfg=read(path(old)/'recipe.json')
 for key in ['roughness','colors']:cfg[key].update(p.get(key,{}))
 assert all(.01<=x<=1 for x in cfg['roughness'].values())
 cfg['exposure']+=float(np.clip(2.2*np.log2(a['ratio'])*p['factor'],-.42,.42))
 if p['action']=='seam':
  q=read('registration.json');fixprint(q['atlases']['print']);save('registration.json',q)
  w.update(registration=sha('registration.json'),revision=v)
  probe=v;d=P('probes')/probe;run(w,d)
 else:assert p['action']=='contact' and probe!=old
 s=read(d/'state.json');assert s['world']==sha(d/'world.json')
 shutil.copyfile(d/'world.json','world.json')
 save('recipes/'+v+'.json',cfg);save('recipes/'+v+'_decision.json',p)
 render(v);freeze(v);new=stats(v)
 assert [i['frame']for i in a['frames']]==[i['frame']for i in new['frames']]
 visual=new['mae']<a['mae'] and new['segment_mae']<=a['segment_mae']
 ok=visual and s['all_pass']
 # Keep a structurally safe candidate for inspection if the previous world exploded.
 diagnostic=bool(not plan['baseline'] and s['all_pass'] and not ok)
 use=ok or diagnostic
 info=dict(old=a,new=new,solver=s['all_pass'],visual_improved=visual,accepted=ok,diagnostic_only=diagnostic,active=v if use else old,source=p['evidence'])
 save(path(v)/'decision.json',info)
 finish(info['active'],probe if use else old)
 print(w['case'],info['active'],ok,diagnostic,new['mae'],new['segment_mae'])
if __name__=='__main__':
 old=P('active.txt').read_text().strip()
 if not __debug__ or P('selection.json').exists():raise RuntimeError('sealed or invalid mode')
 p=read(P(os.environ.get('EGO_DECISIONS',P(__file__).parent))/'pass2.json')[read('world.json')['case']]
 p.update(parent=freeze(old)['mesh'])
 try:evaluate(old,'v2',p)
 except Exception:resume(old);raise

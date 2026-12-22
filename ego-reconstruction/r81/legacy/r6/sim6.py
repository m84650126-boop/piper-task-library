"""Post-freeze physical alignment, never change either set of blind candidates or annotations."""
from common import *
import shutil
d=D/'sim';d.mkdir(exist_ok=True);src=D/'surface'
shutil.copytree(src/'textures',d/'textures',dirs_exist_ok=True)
q=read(src/'spec.json');q['stage']='sim'
wood=next(o for o in q['room'] if o['name']=='wood');before=np.array(wood['pos'])
t=wood['rot'][1];half=wood['size'][2]/2;thick=wood['size'][0]/2
wood['pos'][0]=-.142+np.sin(t)*half-np.cos(t)*thick
wood['pos'][2]=np.cos(t)*half-np.sin(t)*thick
delta=np.array(wood['pos'])-before
save(d/'spec.json',q);save(d/'alignment.json',dict(item='wood',delta_m=delta,reason='Wood tilt was edited around its center. Restore the base edge at x=-0.142 and lowest point on worktop. Same translation for visuals and collision. No other changes.',blind=False));print(delta)

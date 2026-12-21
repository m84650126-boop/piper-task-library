"""Scene adapter: bind semantic surfaces to independent geometry, shading and lighting workers."""
from boot import *
from agent import blender
import cv2, shutil
from assemble import assemble
import xml.etree.ElementTree as ET

def features(im):
    grey=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    H,W=grey.shape
    c=cv2.findContours((grey<68).astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
    out=[]
    for a in c:
        x,y,w,h=cv2.boundingRect(a)
        if 12<w<.44*W and 13<h<.27*H:
            out.append([(x+w/2)/W,(y+h/2)/H,(w-.7)/W,(h-.7)/H])
    return sorted(out)
def recipe(out,profile):
    base=Path('prototype');build=read(base/'build.json')
    k=features(cv2.imread(str(base/'field.png')))
    require(len(k)>30,'insufficient repeated features')
    angle=profile.get('geometry',False)
    x,y=build['support']['anchor']
    shape={}
    if angle:
        a,b,z=build['board']['fit']
        for name,height in [('weighted rail',0.),('roller shade',.359)]:
            shape[name]=dict(width=b-a,xyz=[(a+b)/2-x,-.033,z+height])
        shape['blind cord']=dict(xyz=[b-x+.32,0,z-.24])
        if profile.get('multiview'):
            from refine import refine
            delta=refine([x,y],build['support']['yaw'],shape['blind cord']['xyz'])
            dump(out/'curve.json',delta)
            if delta['support']>delta['before']:
                shape['blind cord']['xyz']+=np.asarray(delta['translation'])
    layers=[dict(target='display',id='coated dielectric',color=[.006,.010,.016],metallic=.08,coat=.8,coat_roughness=.048,roughness=.092,ior=1.51),
      dict(target='lid',id='painted shell',color=[.57,.64,.73],image='print.png',dimensions=[.35,.235],face=1,roughness=.21,metallic=.16,coat=.35,coat_roughness=.12,micro=.032),
      dict(target='key',id='dark relief',color=[.01]*3,image='field.png',array=k,centre=[0,.028,.0178],dimensions=[.303,.112],micro=.12,roughness=.42),
      dict(target='unibody',id='anodised substrate',color=[.44,.51,.62],roughness=.29,metallic=.52,micro=.065),
      dict(target='touchpad',id='etched plate',color=[.36,.415,.51],roughness=.44,metallic=.22,micro=.125)]
    lighting=dict(ambient=[.26,.295,.34],focus=[0,0,0],exposure=-1.6+profile.get('ev',0),emitters=[
        dict(id='broad source',power=60,diameter=1.52,position=[-.64,.08,1.73],rgb=[.94,.98,1]),
        dict(id='area reflection',power=8,diameter=.22,position=[-.23,.81,1.52],rgb=[.93,.97,1]),
        dict(id='side fill',power=9,diameter=1.32,position=[.54,-.4,1.14],rgb=[1,.94,.88])])
    dump(out/'recipe.json',dict(id=out.name,layers=layers,shape=shape,lights=lighting))

def stage(out,profile,priv):
    base=Path('prototype')
    (out/'render').mkdir(exist_ok=True,parents=True)
    for f in ['initial.json','build.json']:shutil.copyfile(base/f,out/f)
    recipe(out,profile)
    blender(str(MOD/'decorate.py'),out/'recipe.json')
    blender(str(HERE/'extract.py'),out/'build.json')
    # R26's passive screening inequality applies to an unsupported open pose.
    # It is invalid at the closed mechanical stop, so screen at the observed open pose.
    from initial import fit
    from video import Run
    run=Run('all')
    cal=np.load(run.job['calibration']['file'])
    start=read(out/'initial.json')
    start['screen_at_open_rad']=float(fit(run,cal['C'][0])['xy_yaw_angle'][-1])
    temp={**start,'xy_yaw_angle':start['xy_yaw_angle'][:3]+[start['screen_at_open_rad']]}
    dump(out/'initial.json',temp)
    spec=priv/'measurement'
    assemble(out,priv/'rig.xml',priv/'prior.json',spec if spec.is_dir() else None)
    dump(out/'initial.json',start)
    c=read(out/'scene.json')
    c['files']['initial.json']=sha(out/'initial.json')
    c['q0'][-1]=0.
    for k,v in zip([6,7,14,15],[.002,-.002,.002,-.002]):c['q0'][k]=v
    tree=ET.parse(out/'world.xml')
    tree.find('option').set('impratio','40')
    for b in tree.findall('.//body'):
        if b.get('name','').endswith(('_link7','_link8','display')):
            for g in b.findall('geom'):
                g.set('solref','.002 1');g.set('solimp','.993 .999 .0005')
    tree.write(out/'world.xml',encoding='utf-8')
    for f in ['world.xml','recipe.json']:c['files'][f]=sha(out/f)
    c['schema']='ego.scene/27.1'
    c['assumptions']=['zero at closed mechanical stop','pair stiffness is a numerical setting, uncalibrated','fixed dual bases']
    dump(out/'scene.json',c)
    print('staged',out,flush=True)
if __name__=='__main__':stage(Path(sys.argv[1]),dict(geometry=bool(int(sys.argv[2]))),Path(sys.argv[3]))

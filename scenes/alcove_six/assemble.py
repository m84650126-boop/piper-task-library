"""Rebuild the combined MuJoCo worlds without changing either source folder."""
from pathlib import Path
import xml.etree.ElementTree as E
import json, hashlib, math, shutil, sys, copy
import numpy as np
import mujoco as mj
D=Path(__file__).resolve().parent
A=D.parent/'alcove'
B=D.parent/'handled5_v3'
sys.path.insert(0,str(B))
from mechanics import ribbon,discover
def read(f):return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def fmt(v):return ' '.join('%.12g'%x for x in v)
def dump(f,d):(D/f).write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
# Base positions in metres, yaw in degrees. Resolve the support height from collision geometry.
layout={'Mug':(-.405,.208,-18),'Fork':(-.286,.164,84),'Cassette':(-.116,.20,-14),
        'FixedJaw':(.257,.206,34),'Bolt':(.368,.16,15),'Nut':(.420,.141,4)}
names={'Mug':'杯子','Fork':'餐叉','Cassette':'卷尺','FixedJaw':'剥线钳','Bolt':'螺栓','Nut':'螺母'}
sources=['inputs/mug.xml','inputs/fork.xml','inputs/tape.xml','models/spring.xml','models/free.xml']
def world(reel=False):
    scene=E.parse(A/'simulation.xml').getroot()
    scene.set('model','Wood gallery | six / '+('reel' if reel else 'flex'))
    scene.find('option').attrib.update(timestep='.00025',ccd_tolerance='1e-10',tolerance='1e-10',impratio='50')
    scene.find('compiler').set('fusestatic','false')
    scene.find('./visual/map').set('znear','.00035')
    w=scene.find('worldbody')
    for name,eye,look,fov in [('Tools',(0,-.59,1.61),(-.016,.19,1.0),34),('Fasteners',(.43,.048,1.04),(.392,.152,.98),32),('Spring',(.23,-.04,1.24),(.222,.168,.979),26)]:
        z=np.subtract(eye,look);z/=np.linalg.norm(z);x=np.cross([0,0,1],z);x/=np.linalg.norm(x)
        E.SubElement(w,'camera',name=name,pos=fmt(eye),xyaxes=fmt(np.r_[x,np.cross(z,x)]),fovy=str(fov))
    table=w.find('.//geom[@name="Counter_run_7"]')
    top=float(table.get('pos').split()[2])+float(table.get('size').split()[2])
    for i,file in enumerate(sources):
        src=B/file;obj=E.parse(src).getroot()
        if file=='inputs/tape.xml' and not reel:
            # Short displayed deployment, with the same physical EI and density as V3.
            law=read(B/'policy.json')['strip'];law.update(min_links=5,spacing_m=.020)
            obj,meta=ribbon.build(src,discover.analyze(src)['mechanisms'][0],law,.10,fixed_root=False)
            assert meta['n']==5
        prefix=f'set{i}_'
        # Align the support envelope of both insulated grips to their visual half-thickness.
        for c in obj.findall('.//geom[@group="3"]'):
            if c.get('name') in ('Lever_handle10','FixedJaw_handle3'):
                size=c.get('size').split()
                c.set('size',' '.join(size[:2]+['.006681']))
        for el in obj.iter():
            # Keep all joint/body identifiers and namespace only resource references.
            for key in ['mesh','material','texture']:
                if el.get(key):el.set(key,prefix+el.get(key))
        for el in obj.find('asset'):
            if 'name'in el.attrib:el.set('name',prefix+el.get('name'))
            if 'file'in el.attrib:
                source=(src.parent/el.get('file')).resolve()
                rel=Path('mesh')/(prefix+source.name)
                shutil.copyfile(source,D/rel);el.set('file',rel.as_posix())
            scene.find('asset').append(el)
        for b in obj.findall('./worldbody/body'):
            k=b.get('name');x,y,yaw=layout[k]
            b.attrib.pop('euler',None)
            b.set('pos',fmt([x,y,top+.075]));angle=math.radians(yaw)*.5
            b.set('quat',fmt([math.cos(angle),0,0,math.sin(angle)]));w.append(b)
        for tag in ['actuator','tendon','equality','deformable','contact','sensor']:
            if obj.find(tag) is not None and len(obj.find(tag)):
                if scene.find(tag) is None:E.SubElement(scene,tag)
                scene.find(tag).extend(obj.find(tag))
    path=D/('reel.xml' if reel else 'simulation.xml')
    def save():
        E.indent(scene)
        E.ElementTree(scene).write(path,encoding='utf-8')
        return mj.MjModel.from_xml_path(str(path))
    m=save();d=mj.MjData(m);mj.mj_forward(m,d)
    placement={};tid=m.geom('Counter_run_7').id
    for root,(x,y,yaw) in layout.items():
        body=m.body(root).id
        ids=[g for g in range(m.ngeom)if m.body_rootid[m.geom_bodyid[g]]==body and m.geom_contype[g] and (m.geom_conaffinity[g]&1 or m.geom_contype[g]&1)]
        gap=min(mj.mj_geomDistance(m,d,tid,g,.2,None) for g in ids)
        z=top+.075-gap+.00012
        w.find('body[@name="'+root+'"]').set('pos',fmt([x,y,z]))
        placement[root]=dict(label=names[root],position=[x,y,z],yaw_deg=yaw,root_mj=body,n_collision=len(ids))
    m=save();d=mj.MjData(m);mj.mj_forward(m,d)
    print(path.name,m.nbody,m.ngeom,m.nv,m.nu,'initial ncon',d.ncon,flush=True)
    if not reel:
        dump('placement.json',dict(worktop_z=top,worktop_geom='Counter_run_7',objects=placement,original=read(A/'simulation.json')['roles'],version=mj.__version__,sources={str(p.relative_to(D.parent).as_posix()):hashlib.sha256(p.read_bytes()).hexdigest() for p in [A/'simulation.xml',B/'policy.json',*[B/f for f in sources]]}))
    for k in placement:print(k,d.body(k).xpos,flush=True)
    if d.ncon:print([(m.geom(int(a)).name,m.geom(int(b)).name) for a,b in d.contact.geom[:5]])
if __name__=='__main__':
    shutil.copytree(A/'mesh',D/'mesh',dirs_exist_ok=True)
    shutil.copytree(A/'vendor',D/'vendor',dirs_exist_ok=True)
    shutil.copyfile(A/'Open_MuJoCo.cmd',D/'Open_MuJoCo.cmd')
    world()
    world(True)


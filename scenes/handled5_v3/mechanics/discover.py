"""Reflect model topology and SI geometry. No semantic name dictionary."""
import xml.etree.ElementTree as E
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial.transform import Rotation as Rotation
import hashlib, json, math
from copy import deepcopy
def nums(e,attr,default='0 0 0'):
    return np.fromstring(e.get(attr,default),sep=' ')
def fmt(v):return ' '.join(f'{x:.12g}' for x in v)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,obj):
    Path(p).parent.mkdir(exist_ok=True,parents=True)
    Path(p).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist()),'utf8')
def save(root,p):
    Path(p).parent.mkdir(exist_ok=True,parents=True)
    E.indent(root);E.ElementTree(root).write(str(p),encoding="utf-8")
def spans(root):
    # A screw flank is a family of copies of a convex profile translated while rotating.
    # Restrict this compiler to explicit local-Z meshes in radians. Require a full turn.
    result=[]
    shapes={e.get('name'):e for e in root.findall('./asset/mesh[@vertex]')}
    for b in root.iter('body'):
        groups=defaultdict(list)
        for geom in b.findall('geom[@mesh]'):
            if geom.get('mesh') in shapes and geom.get('quat') and geom.get('contype','1')!='0':
                groups[geom.get('mesh')].append(geom)
        for asset,geoms in groups.items():
            if len(geoms)<10:continue
            pos=np.array([nums(g,'pos') for g in geoms])
            if np.max(np.abs(pos[:,:2]))>1e-8:continue
            z=pos[:,2];order=np.argsort(z);z=z[order]
            quats=np.array([nums(g,'quat')for g in geoms])[order]
            if np.max(abs(quats[:,1:3]))>1e-7:continue
            a=np.unwrap(2*np.arctan2(quats[:,3],quats[:,0]))
            if np.ptp(a)<6.27 or np.ptp(z)<1e-6:continue
            slope,intercept=np.polyfit(a,z,1)
            pitch=2*np.pi*slope
            if np.max(abs(z-(a*slope+intercept)))>abs(pitch)*.01:continue
            v=nums(shapes[asset],'vertex').reshape(-1,3)
            r=np.linalg.norm(v[:,:2],axis=1)
            low=np.ptp(v[r<np.min(r)+np.ptp(r)*.15,2])
            high=np.ptp(v[r>np.max(r)-np.ptp(r)*.15,2])
            if min(low,high)<=0 or abs(low-high)<abs(pitch)*.05:continue
            result.append(dict(kind='external' if low>high else 'internal',body=b.get('name'),profile=asset,
                pitch=pitch,rmin=r.min(),rmax=r.max(),axial_range=[z.min(),z.max()],pieces=len(geoms)))
    return result
def analyze(path):
    root=E.parse(path).getroot()
    if root.tag!='mujoco':raise ValueError("expected MJCF")
    joints={n.get('name'):n for n in root.findall('.//body/joint[@name]')}
    owners={o.get('name'):b.get('name')for b in root.iter('body') for o in b if o.tag in ('joint','site')}
    found=[];evidence=[]
    for e in root.findall('./equality/joint'):
        f=e.get('joint1');r=e.get('joint2')
        if f not in joints or r not in joints:continue
        law=nums(e,'polycoef')
        if joints[f].get('type')=='slide' and joints[r].get('type','hinge')=='hinge' and len(law)==5 and law[1]>0 and law[2]<0:
            rng=nums(joints[f],'range','0 0')
            found.append(dict(family='wound_strip',feed=f,drum=r,exit_body=owners[f],stroke=rng[1],radius=law[1],layer=-4*math.pi*law[2],
                force_path=['external pull','strip tension','drum moment','torsion spring / independent friction contacts'],
                tests=['distributed_load','gap_scan','disable_contact','feed_release']))
    drive={e.get('tendon'):e.get('name')for e in root.findall('./actuator/*[@tendon]')}
    for e in root.findall('./tendon/spatial'):
        if float(e.get('stiffness','0'))<=0:continue
        sites=[n.get('site') for n in e.findall('site')]
        if len(sites)!=2:continue
        candidates=[]
        for other in root.findall('./tendon/spatial'):
            if other.get('name') not in drive:continue
            if {owners.get(s.get('site')) for s in other.findall('site')}=={owners.get(s) for s in sites}:candidates.append(drive[other.get('name')])
        found.append(dict(family='axial_spring',element=e.get('name'),seats=sites,actuators=candidates,
            nominal=[float(e.get(field,'0')) for field in ('stiffness','damping','springlength')],
            force_path=['applied load','relative seat motion','elastic force + viscous force','passive recovery'],
            tests=['release','zero_stiffness','damping_sweep','rank','heldout_force']))
    flanks=spans(root)
    for male in [e for e in flanks if e['kind']=='external']:
        for female in [e for e in flanks if e['kind']=='internal']:
            if male['body']==female['body'] or abs(male['pitch']/female['pitch']-1)>.01:continue
            if not male['rmin']<female['rmin']<male['rmax']<female['rmax']:continue
            found.append(dict(family='helical_contact',male=male,female=female,
                force_path=['relative torque + axial approach','flank contact normals','radial reaction + axial feed'],
                tests=['free_body_capture','no_flanks','no_spin','reverse','misalignment']))
    generic='unpaired_flank' if flanks else ('unclassified_articulation' if joints else 'rigid_or_static')
    return dict(source=Path(path).name,sha256=sha(path),mechanisms=found,features=flanks,
                status='PLANNED' if found else 'REVIEW',reason=None if found else generic,
                counts=dict(bodies=len(list(root.iter('body'))),joints=len(joints),free=len(list(root.iter('freejoint'))),
                    constraints=len(root.findall('./equality/*')),contacts=len([g for g in root.findall('.//body/geom') if g.get('contype','1')!='0'])))
def absolute_meshes(root,path):
    folder=Path(path).resolve().parent
    comp=root.find('compiler')
    if comp is not None:
        folder=folder/comp.get('meshdir',comp.get('assetdir',''))
        comp.attrib.pop('meshdir',None)
    for m in root.findall('./asset/mesh[@file]'):
        m.set('file',str((folder/m.get('file')).resolve()))
def move_meshes(root,source,dst):
    import shutil
    absolute_meshes(root,source)
    for e in root.findall('./asset/mesh[@file]'):
        old=Path(e.get('file'));rel=Path('mesh')/old.name;target=Path(dst).parent/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.is_file() and sha(target)!=sha(old):raise ValueError('ambiguous mesh name')
        if not target.is_file():shutil.copyfile(old,target)
        e.set('file',rel.as_posix())


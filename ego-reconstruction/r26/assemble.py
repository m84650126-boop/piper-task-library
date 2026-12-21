"""Bind visual geometry, parameters and fixed rig to a single metric world."""
from common import *
from scipy.spatial.transform import Rotation as R
import xml.etree.ElementTree as ET
import mujoco as mj

def parameters(root,prior_path,calibrated=None):
    # Prior predictive screen. Only the initial observation is used. No claim about external hand force.
    rng=np.random.default_rng(2601)
    pri=read(prior_path)['prior']
    n=16384
    keys=['total_kg','lid_kg','drag_Nm','damping_Nms','pad_mu_k','env_mu']
    def draw(k):
        lo,med,hi=pri[k]
        u=rng.normal(size=n)
        return med*np.exp(np.where(u<0,np.log(med/lo),np.log(hi/med))*u/1.645)
    A=np.column_stack([draw(k)for k in keys])
    q=read(root/'initial.json')['xy_yaw_angle'][-1]
    good=(A[:,0]>A[:,1]*1.6)&(A[:,2]>A[:,1]*9.81*.1175*abs(np.cos(q)))
    keep=A[good];require(len(keep)>500,'degenerate prior')
    np.savez_compressed(root/'ensemble.npz',draws=A,selected=good,keys=keys)
    bounds=dict(zip(keys,np.percentile(keep,[5,50,95],axis=0).T))
    p=dict(zip(keys,np.median(keep,axis=0)))
    if calibrated:
        from identify import measured
        p.update(measured(root,calibrated))
    p['base_kg']=p['total_kg']-p['lid_kg']
    require(min(p.values())>0,'physical range')
    p['axis_I']=p['lid_kg']*((.235**2+.0075**2)/12+.1175**2)
    dump(root/'params.json',dict(prior_sha=sha(prior_path),sample_count=n,kept=len(keep),prior_predictive_05_50_95=bounds,
         criterion='base mass and assumed passive equilibrium after release. This is an engineering filter, not measured likelihood.',
         selected=p,source='instrument fit candidate' if calibrated else 'R23 marginal priors plus reconstructed class geometry',calibration=sha(root/'instrument.json') if calibrated else None,
         equipment_samples=0 if not calibrated else read(root/'instrument.json')['test_count']))
    return p

def quat(Q):return vec(np.roll(R.from_matrix(Q).as_quat(),1))
def assemble(root,rig,prior,calibrated=None):
    root=root.resolve();rig=rig.resolve()
    p=parameters(root,prior,calibrated)
    init=read(root/'initial.json')
    x,y,yaw,angle=init['xy_yaw_angle']
    # Registration is computed once, without moving either mount in the rig frame.
    Q=R.from_euler('z',np.pi-yaw).as_matrix()
    W=transform([0,0,.78]-Q@np.array([x,y,0]),Q)
    tree=ET.parse(rig);world=tree.find('worldbody')
    meshes={}
    for g in tree.findall('asset/mesh'):
        if not g.get('file'):continue
        f=(rig.parent/g.get('file')).resolve()
        meshes[str(f)]=sha(f)
        g.set('file',os.path.relpath(f,root).replace(chr(92),'/'))
    for e in list(world):
        if e.tag=='geom' or e.get('mocap')=='true':world.remove(e)
    b=world.find("body[@name='chassis']");lid=b.find("body[@name='display']")
    bounds=read(root/'bounds.json');parts=bounds['parts']
    table=[]
    for v in parts:
        if v['node']!='room':continue
        name=v['id']
        v['collider']='env_'+name
        M=W@transform(v['center'],np.array(v['rotation']))
        args=dict(type='box',size=vec(np.maximum(v['size'],.0002)*.5),quat=quat(M[:3,:3]))
        if name.startswith(('cap','wire stop','rim','insert','ring')):
            args.update(type='cylinder',size=vec(np.array(v['size'])[::2]/2))
        ET.SubElement(world,'geom',name=v['collider'],pos=vec(M[:3,3]),friction=vec([p['env_mu'],.002,.0001]),solref='.003 1',solimp='.95 .999 .001',**args)
        table.append(v['collider'])
    base_mass=sum(float(o.get('mass')) for o in b.findall('geom'))
    for o in b.findall('geom'):
        o.set('mass',str(float(o.get('mass'))*p['base_kg']/base_mass))
        o.set('friction',vec([p['pad_mu_k'],.002,.0001]))
    for v in parts:
        if v['node']=='room':continue
        v['collider']='lid' if v['node']=='display' else 'keyfield' if v['id'].startswith('key') else 'shell'
        if v['id'] in ('lid','unibody'):
            o=(lid if v['id']=='lid' else b).find("geom[@name='%s']"%v['collider'])
            o.set('size',vec(.5*np.array(v['size'])));o.set('pos',vec(v['center']))
    lid.set('pos',vec(bounds['pivot']))
    lid.find('geom').set('mass',str(p['lid_kg']))
    hinge=lid.find('joint')
    hinge.set('damping',str(p['damping_Nms']));hinge.set('frictionloss',str(p['drag_Nm']))
    tree.find('option').set('timestep','.0005')
    ET.SubElement(tree.getroot(),'size',memory='32M') if tree.find('size') is None else None
    tree.write(root/'world.xml',encoding='utf-8')
    model=mj.MjModel.from_xml_path(str(root/'world.xml'))
    require(model.nu==14 and model.nq==24 and max(model.actuator_trnid[:,0])<16 and not model.nmocap,'unexpected rig')
    q=model.qpos0.copy()
    q[:16]=[-.8,1.4,-1.55,0,1.08,0,.014,-.014,.8,1.4,-1.55,0,1.08,0,.014,-.014]
    q[-1]=angle
    data=mj.MjData(model);data.qpos[:]=q;mj.mj_forward(model,data)
    mounts={s:data.body(s+'_arm_mount').xpos.copy() for s in ('left','right')}
    checks=dict(hinge=model.dof_frictionloss[-1],damping=model.dof_damping[-1],mass=[model.body(c).mass[0] for c in ('chassis','display')],feet=model.geom('foot0').friction[0],desk=model.geom('env_worktop').friction[0])
    require(np.allclose([*checks['mass'],checks['hinge'],checks['damping'],checks['feet'],checks['desk']],[p[k]for k in ('base_kg','lid_kg','drag_Nm','damping_Nms','pad_mu_k','env_mu')]),'readback mismatch')
    require(all(model.body(s+'_arm_mount').weldid[0]==0 for s in mounts),'floating robot')
    files={f:sha(root/f) for f in ['world.xml','render/final.blend','params.json','bounds.json','initial.json','build.json','ensemble.npz']}
    files.update({os.path.relpath(f,root).replace(chr(92),'/'):h for f,h in meshes.items()})
    card=dict(schema='ego.scene/26.1',units='m kg s rad',files=files,rig_sha=sha(rig),world_from_vision=W,q0=q,
        mounts=mounts,pivot=bounds['pivot'],joint=dict(id='hinge',parent='chassis',child='display',axis=[-1,0,0],limits=model.jnt_range[-1]),
        assets=[dict(id='laptop',root='Free chassis',body='chassis',support='env_worktop',feet=['foot'+str(i)for i in range(4)]),dict(id='screen',root='Hinge axis',body='display',joint='hinge')],
        environment=dict(colliders=table,material='wood hypothesis',layers='finish unknown',support='rigid world-fixed slab, legs not observed',contact_rule='MuJoCo equal priority component maximum',uncalibrated=True),
        solver='MuJoCo '+mj.__version__,readback=checks,parts=parts)
    dump(root/'scene.json',card)
    print('world',model.ngeom,'readback',checks,'angle',np.rad2deg(angle),'initial contacts',data.ncon)
def load(root):
    card=read(root/'scene.json')
    for f,h in card['files'].items():require(sha(root/f)==h,'asset drift '+f)
    return card,mj.MjModel.from_xml_path(str(root/'world.xml'))
if __name__=='__main__':assemble(*map(Path,sys.argv[1:]))

"""Offline attestation. Can run on a bundle without the raw video, poses or captures."""
from common import *
from assemble import load
from simulate import replay
import mujoco as mj
from scipy.spatial.transform import Rotation

def verify(root):
    card,m=load(root)
    r=read(root/'dynamics/run.json')
    require(r['scene']==sha(root/'scene.json') and r['protocol']==sha(HERE/'protocol.json'),'revision')
    tr=root/'dynamics/both.npz';z=np.load(tr)
    require(sha(tr)==r['results']['both']['hash'] and np.array_equal(z['q'][0],card['q0']),'trace drift')
    require(m.nu==14 and m.nmocap==0 and max(m.actuator_trnid[:,0])<16,'foreign actuator')
    require(m.njnt==18 and m.jnt_type[16]==mj.mjtJoint.mjJNT_FREE and m.joint('hinge').id==17,'wrong topology')
    require(all(m.body(k+'_arm_mount').weldid[0]==0 for k in ('left','right')),'floating base')
    err=replay(m,z);require(err<=1e-8,'replay drift')
    poses=read(root/'play/states.json')
    require(poses['trace']==sha(tr) and poses['scene']==r['scene'],'states drift')
    T=np.linalg.inv(card['world_from_vision']);dev=0.
    d=mj.MjData(m)
    for p in poses['poses']:
        d.qpos[:]=z['q'][p['index']];mj.mj_forward(m,d)
        pairs=[(d.body('chassis'),p['base']),(d.body('display'),p['lid'])]
        pairs.extend((d.geom(g['id']),X) for g,X in zip(poses['robot'],p['robot'],strict=True))
        for b,X in pairs:dev=max(dev,abs(T@transform(b.xpos,b.xmat.reshape(3,3))-X).max())
    require(dev<=1e-8,'FK mismatch')
    result=dict(replay=err,forward_kinematics=dev,solver_frames=len(poses['poses']),rig_meshes=len(poses['robot']),bindings=len(card['files']),mujoco=mj.__version__,python=sys.version.split()[0],numpy=np.__version__)
    log=root/'play/motion/log.json'
    if log.exists():
        frames=read(log)
        require(len(frames)==len(poses['poses']),'incomplete movie')
        for a,p in zip(frames,poses['poses']):
            require(a['index']==p['index'] and a['max_error']<=3e-6 and sha(log.parent/('%03d.png'%a['frame']))==a['sha'],'movie drift')
        result['max_frame_matrix_error']=max(f['max_error']for f in frames)
    return result
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1]))))

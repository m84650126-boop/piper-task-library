"""Interactive MuJoCo. Supports both live controls and a repeatable integration check."""
import json,time,argparse
from pathlib import Path
import numpy as np, mujoco as mj
D=Path(__file__).resolve().parent
def step(d,m,i,tag):
    t=i/480.
    d.xfrc_applied[:]=0.
    if tag in ('open','eachDoor'):
        u=np.clip(min((t-.18)/.93,3.25-t),0,1)
        angle=np.radians(68)*(.5-.5*np.cos(np.pi*u))
        if tag=='eachDoor':d.ctrl[:]=angle
        else:
            for key in ('High_03','High_04','Low_09','Low_10'):
                d.ctrl[m.actuator(key+'_act').id]=angle
    if tag in ('push','pull') and .5<=t<.7:
        d.xfrc_applied[m.body('Fern_east').id,0]=(1 if tag=='push'else -1)*7.65
    mj.mj_step(m,d)
def check(m):
    records=json.loads((D/'simulation.json').read_text())
    ids=[m.body(k).id for k in records['roles']]
    frames=np.load(D/'motion.npz')
    report={}
    for tag in ['rest','eachDoor','open','push','pull']:
        d=mj.MjData(m);mj.mj_forward(m,d)
        trace=[]
        for i in range(1920):
            step(d,m,i,tag)
            if i%16==0:trace.append(np.c_[d.xpos[ids],d.xquat[ids]])
        a=np.array(trace);b=frames[tag+'480']
        pos=1000*np.linalg.norm(a[:,:,:3]-b[:,:,:3],axis=-1).max()
        angle=np.degrees(2*np.arccos(np.clip(abs((a[:,:,3:]*b[:,:,3:]).sum(2)),0,1))).max()
        report[tag]=dict(max_xyz_mm=float(pos),max_angle_deg=float(angle))
        print(tag,report[tag],flush=True)
        assert np.isfinite(d.qpos).all() and pos<.2 and angle<.15
    return report
def view(m):
    import mujoco.viewer
    d=mj.MjData(m)
    # Commands are applied on the physics thread.
    actions=[]
    with mujoco.viewer.launch_passive(m,d,key_callback=lambda key:actions.append(key)) as v:
        v.cam.type=mj.mjtCamera.mjCAMERA_FIXED
        v.cam.fixedcamid=m.camera('Photo_2').id
        i=0;tag=None
        while v.is_running():
            tick=time.monotonic()
            while actions:
                key=actions.pop(0)
                if 48<=key<=55:v.opt.geomgroup[:]=[1,1,1,0,0,0]
                if key in [49,50,51,52,48]:
                    tag={49:'open',50:'eachDoor',51:'push',52:'pull',48:None}[key]
                    mj.mj_resetData(m,d);i=0
                elif key in (53,54):
                    v.cam.type=mj.mjtCamera.mjCAMERA_FIXED
                    v.cam.fixedcamid=m.camera('Photo_'+str(key-52)).id
                elif key==55:
                    v.cam.type=mj.mjtCamera.mjCAMERA_FREE
                    v.cam.azimuth=90;v.cam.elevation=-6;v.cam.distance=5.4;v.cam.lookat[:]=[0,0,1.55]
            for _ in range(8):
                if tag and i<1920:step(d,m,i,tag)
                else:
                    d.xfrc_applied[:]=0;mj.mj_step(m,d)
                i+=1
            v.sync()
            time.sleep(max(0,8*m.opt.timestep-(time.monotonic()-tick)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    p.add_argument('--proxy',action='store_true')
    p.add_argument('--render',action='store_true')
    a=p.parse_args()
    m=mj.MjModel.from_xml_path(str(D/('contact.xml' if a.proxy else 'simulation.xml')))
    if a.check:
        out=check(m)
        if not a.proxy:(D/'verification.json').write_text(json.dumps(out,indent=2))
    if a.render:
        import cv2
        d=mj.MjData(m);mj.mj_forward(m,d)
        with mj.Renderer(m,height=720,width=960) as r:
            r.update_scene(d,camera='Photo_2')
            cv2.imwrite(str(D/('proxy.png' if a.proxy else 'physical.png')),cv2.cvtColor(r.render(),cv2.COLOR_RGB2BGR))
    if not a.check and not a.render:view(m)


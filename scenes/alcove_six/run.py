"""Run the combined scene. --check runs contact, independence and cabinet regressions."""
from pathlib import Path
import time, argparse, json, math
import numpy as np, mujoco as mj
D=Path(__file__).resolve().parent
data=json.loads((D/'placement.json').read_text('utf8'))
roots=list(data['objects'])
def load(reel=False):
    return mj.MjModel.from_xml_path(str(D/('reel.xml' if reel else 'simulation.xml')))
def action(m,d,tag,t):
    if tag=='doors':
        r=min(1,max(0,min((t-.25)/.88,(3.22-t)/.94)))
        d.ctrl[:24]=np.deg2rad(68)*(.5-.5*np.cos(np.pi*r))
    if tag=='grip':
        d.actuator('grip_force_N').ctrl[:]=min(1,max(0,min((t-.25)*4,(1.45-t)*8)))*5.0
    if tag=='push':
        d.xfrc_applied[m.body('Fern_east').id,0]=7.65 if .45<=t<.65 else 0
def check(m,reel=False):
    tid=m.geom(data['worktop_geom']).id
    names=data['original']+roots+['Lever','ThumbLock','Brake','Blade00']+([] if reel else ['span_'+str(i) for i in range(1,6)])
    ids=[m.body(k).id for k in names];new=np.array([m.body(k).id for k in roots])
    assert m.njnt>=38 and sum(m.jnt_type==0)==14 and len(set(m.body_rootid[new]))==6
    rid=m.body_rootid[m.geom_bodyid];important=set(new)
    def supports(d):
        ab=d.contact.geom
        return [m.body(int(b)).name for b in sorted(important.intersection(rid[ab[(ab==tid).any(1)].reshape(-1)]))]
    report=dict(engine=mj.__version__,timestep=m.opt.timestep,nv=m.nv,free_roots=int(sum(m.jnt_type==0)),trials={})
    steps=round(1/m.opt.timestep)
    tracks={};errors=[];save=None
    for tag,seconds in ([('rest',1)] if reel else [('doors',4),('grip',2),('push',2)]):
        d=mj.MjData(m);mj.mj_forward(m,d)
        assert d.ncon==0
        peak=0;travel=0;drift=0;other=set();height=None;maxq=0;minopen=0
        poses=[]; qangles=[]
        for i in range(steps*seconds+1):
            if i%100==0:
                if i>0:mj.mj_forward(m,d)
                if i==steps//2:
                    height=d.xpos[new].copy()
                    if save is None:save=d.qpos.copy()
                if height is not None:drift=max(drift,np.linalg.norm(d.xpos[new]-height,axis=1).max())
                poses.append(np.c_[d.xpos[ids],d.xquat[ids]].round(9).tolist())
                qangles.append(round(float(d.joint('close').qpos[0]),8))
                maxq=max(maxq,abs(qangles[-1]))
                minopen=max(minopen,float(np.min(np.degrees(d.qpos[:24]))))
                if d.ncon:
                    ab=d.contact.geom
                    filt=ab[(ab!=tid).all(1)]
                    for a,b in rid[filt]:
                        if a!=b and (a in important or b in important):other.add((m.body(int(a)).name,m.body(int(b)).name))
            if i==seconds*steps:break
            action(m,d,tag,i/steps)
            mj.mj_step(m,d)
            if d.ncon:peak=max(peak,-float(d.contact.dist.min()))
            if i%1000==0:assert abs(d.time-(i+1)/steps)<1e-6 and np.isfinite(d.qpos).all()
        contacts=supports(d)
        entry=dict(resting_on_table=contacts,peak_overlap_mm=1000*peak,unintended_pairs=sorted(other),max_root_travel_after_0_5s_mm=float(drift*1000),min_peak_open_deg=minopen,max_residual_door_deg=float(np.max(abs(np.degrees(d.qpos[:24])))),max_grip_deg=math.degrees(maxq),end_grip_deg=math.degrees(qangles[-1]),fern_mm=1000*(poses[-1][31][0]-poses[0][31][0]))
        report['trials'][tag]=entry
        tracks[tag]=dict(poses=poses,close=qangles)
        print(tag,entry,flush=True)
        if len(contacts)!=6 or other or peak>.001:errors.append('contact '+tag)
        if tag in ('rest','doors') and drift>.001:errors.append('drift '+tag)
        if tag=='doors' and (minopen<65 or entry['max_residual_door_deg']>.5):errors.append('doors')
        if tag=='grip' and (entry['max_grip_deg']<10 or abs(entry['end_grip_deg'])>1):errors.append('grip')
    lifts={}
    for index,b in enumerate(new):
        d=mj.MjData(m);d.qpos[:]=save;mj.mj_forward(m,d);start=d.xpos[new].copy()
        # Force is applied at the root COM, no joint command or pose edit during the trial.
        d.xfrc_applied[b,2]=float(m.body_subtreemass[b])*19.62
        mj.mj_step(m,d,nstep=round(.04*steps))
        mj.mj_forward(m,d)
        dis=d.xpos[new]-start;up=1000*dis[index,2];other=np.max(np.linalg.norm(np.delete(dis,index,axis=0),axis=1))*1000
        lifts[roots[index]]=dict(force_N=float(d.xfrc_applied[b,2]),up_mm=float(up),others_mm=float(other))
        if up<2 or other>1:errors.append('independent motion '+roots[index])
    report.update(lifts=lifts,errors=errors)
    print('lifts',[(k,round(v['up_mm'],3),round(v['others_mm'],3))for k,v in lifts.items()],errors,flush=True)
    if not reel:
        (D/'motion.js').write_text('const motion='+json.dumps(dict(names=names,hz=40,tracks=tracks),separators=(',',':'))+';','utf8')
        (D/'settled.json').write_text(json.dumps(dict(zip(names,tracks['doors']['poses'][20])),indent=2),'utf8')
    (D/('reel_check.json'if reel else 'check.json')).write_text(json.dumps(report,indent=2),'utf8')
    if errors:raise RuntimeError(errors)
def view(m):
    import mujoco.viewer
    d=mj.MjData(m);keys=[];tag='';start=0
    with mujoco.viewer.launch_passive(m,d,key_callback=keys.append) as v:
        def cam(name):
            v.cam.type=mj.mjtCamera.mjCAMERA_FIXED;v.cam.fixedcamid=m.camera(name).id
        cam('Tools');v.opt.geomgroup[:]=[1,1,1,0,0,0]
        while v.is_running():
            t=time.perf_counter()
            while keys:
                key=keys.pop(0)
                if 48<=key<=51:
                    tag=['','doors','grip','push'][key-48];mj.mj_resetData(m,d);start=0
                elif 52<=key<=55:cam(['Tools','Photo_2','Fasteners','Spring'][key-52])
                elif key==56:
                    v.cam.type=mj.mjtCamera.mjCAMERA_FREE
                    v.cam.lookat[:]=[0,.18,.984];v.cam.azimuth=90;v.cam.elevation=-36;v.cam.distance=1.08
            for _ in range(64):
                if tag:
                    action(m,d,tag,d.time-start)
                    if d.time-start>=4:tag=''
                mj.mj_step(m,d)
            v.sync();time.sleep(max(0,64*m.opt.timestep-(time.perf_counter()-t)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--reel',action='store_true');a=p.parse_args();model=load(a.reel)
    if a.check:check(model,a.reel)
    else:view(model)


"""A blind score never substitutes for full appearance, geometry and hardware checks."""
from boot import *
from cycle import score
from video import Run
import gates, cv2

def check_motion(z):
    s=z['stats'];deg=np.rad2deg(z['q'][:,-1]);n=round(rules['release_s']/DT)
    return bool(deg[0]==0 and deg.max()>=rules['opening_min_deg'] and
                np.max(abs(deg[-n:]))<=rules['closed_max_deg'] and
                np.min(s[:,:2].max(0))>rules['min_touch_N'] and np.max(s[-n:,:2])<rules['release_force_N'])
def audit(k):
    out=Path('round%d'%k); run=Run('all');view=out/'visual'
    ids=run.job['rounds'][k-1]
    require(sha(UP/'policy.json')==rules['policy_sha256'],'policy changed')
    policy=read(UP/'policy.json');p=policy['physical']
    c,m=load(out);scene=sha(out/'scene.json')
    static=read(out/'render/trace.json')
    require(sha(out/'render/final.blend')==static['asset'] and sha(out/'render/job.json')==static['input'],'render changed')
    require(read(out/'render/job.json')['scene']==scene,'wrong render version')
    vv=score(out);diag=[]
    for j,(i,v) in enumerate(zip(ids,static['views'],strict=True),1):
        a=view/f'r{j}.png';b=view/f'c{j}.png'
        require(v['frame']==i and v['png']==sha(b) and sha(a)==run.receipt['media'][0]['files'][f'held/0_{i}.png'],'pair changed')
        A=cv2.imread(str(a));B=cv2.imread(str(b))
        diag.append(float(cv2.absdiff(A,B).mean()))
    visual=gates.visual(dict(**vv,fit_frames=sorted(run.train),frames=[dict(frame=i) for i in ids],
            blind_review_pass=vv['blind']['passed']),policy['visual'])
    sims=out/'sim';inv=read(out/'key.json');jury=read(out/'motion/verdict.json')
    require(set(inv.values())=={'active','half','decoupled','idle'} and len(inv)==4,'key')
    for name,h in read(out/'motion_binding.json').items():require(sha(out/'motion'/name)==h,'anonymous evidence changed')
    s={};z={};rows={}
    for key,name in inv.items():
        f=sims/(name+'.npz');s[name]=u=read(f.with_suffix('.json'));z[name]=a=np.load(f)
        require(sha(f)==u['trace'] and u['scene']==scene and np.array_equal(a['q'][0],c['q0']),'trace drift')
        require(hashlib.sha256(a['cmd'].tobytes()).hexdigest()==u['cmd_digest'],'commands')
        travel=check_motion(a)
        peak=lambda token:max([v for pair,v in u['incidents'].items() if token in pair]+[0.])
        rows[name]=dict(key=key,travel=travel,blind=key in jury['travel'],numerical_blind=key in jury['numerical'],
             housing_N=peak('gripper_base'),pad_self_N=peak('_pad_'),max_N=float(a['stats'][:,4].max()),
             release_deg=float(abs(np.rad2deg(a['q'][-20:,-1])).max()),max_base_mm=float(1000*np.linalg.norm(a['q'][:,16:19]-a['q'][0,16:19],axis=1).max()))
    require(s['active']['cmd_digest']==s['half']['cmd_digest']==s['decoupled']['cmd_digest'],'counterfactual commands')
    require(np.all(z['idle']['cmd']==z['active']['cmd'][0]),'idle')
    a,b=z['active']['q'],z['half']['q']
    play=read(out/'play/states.json');receipt=read(out/'play/receipt.json')
    require(play['visual']==static['asset'] and play['trace']==s['active']['trace'] and play['scene']==scene,'playback binding')
    for r in receipt:require(sha(out/'play'/r['file'])==r['sha'] and r['pose_error']<2e-6 and abs(r['angle']-a[r['index'],-1])<1e-10,'FK mismatch')
    rp=read(out/'replay.json') if (out/'replay.json').exists() else {}
    verified=rp.get('trace')==play['trace'] and rp.get('max_abs_error',1)<1e-8
    drift=float(abs(np.rad2deg(z['idle']['q'][:,-1])).max())
    ph=dict(assembly_verified=bool(all(m.body(x+'_arm_mount').weldid[0]==0 for x in ('left','right')) and len(c['environment']['colliders']) and m.nu==14 and not m.nmocap),
        finite_and_bounded=bool(verified and all(s[v]['clean'] and np.isfinite(z[v]['stats']).all() for v in ['active','half'])),
        passive_verified=bool(drift<=p['max_free_drift_deg'] and not rows['decoupled']['travel']),
        initial_overlap_mm=s['active']['initial_overlap_mm'],penetration_mm=max(s[v]['pen'] for v in ('active','half')),
        step_delta_mm=float(np.linalg.norm(a[-1,16:19]-b[-1,16:19])*1000),step_delta_deg=abs(s['active']['closed']-s['half']['closed']),free_drift_deg=drift)
    physical=gates.physical(ph,p,'hinge')
    ok=all(rows[n]['travel'] and rows[n]['blind'] and rows[n]['numerical_blind'] and s[n]['clean'] for n in ['active','half'])
    result=dict(scene=scene,frames=ids,static=vv,raw_frame_mae_including_moving_objects=diag,visual=visual,physical=physical,
        numerical=ph,interaction=rows,reintegrated=verified,peak_angle_path_delta_deg=float(np.max(abs(np.rad2deg(a[:,-1]-b[:,-1])))),
        rig_visible_all=all(r['rig_visible'] for r in receipt),max_render_error=max(r['pose_error'] for r in receipt),
        evidence={n:sha(out/n) for n in ['visual/reference.md','visual/verdict.json','visual/points.json','motion/verdict.json','render/trace.json','policy.json']},
        eligible=bool(ok and verified and physical['status']==visual['status']=='PASS'))
    dump(out/'audit.json',result)
    print(k,vv,ph,rows['active'],result['eligible'])
    return result
if __name__=='__main__':
    for k in sys.argv[1:]:audit(int(k))

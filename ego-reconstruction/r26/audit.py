"""Use the unchanged R18.1 gates. Instrument inputs never certify whole-scene response."""
from common import *
from assemble import load
import gates, review

def review_packet(root,refs_only=False):
    import shutil
    r=root/'blind';r.mkdir(exist_ok=True)
    def copy(src,dst):
        if dst.exists():require(sha(src)==sha(dst),'do not reuse reviews')
        else:shutil.copyfile(src,dst)
    copy(UP/'rubric.md',r/'rubric.md')
    for k,v in enumerate(read(root/'review_cameras.json'),1):
        copy(root/f"raw/held/0_{v['frame']}.png",r/f'r{k}.png')
        if not refs_only:
            require((r/'reference.md').is_file(),'freeze reference first')
            copy(root/f'play/view{k}.png',r/f'c{k}.png')

def audit(root):
    policy=read(UP/'policy.json');protocol=read(HERE/'protocol.json')
    require(sha(UP/'policy.json')==protocol['policy'],'policy drift')
    card,m=load(root)
    run=read(root/'dynamics/run.json')
    require(run['scene']==sha(root/'scene.json') and run['protocol']==sha(HERE/'protocol.json'),'wrong scene')
    results=run['results'];z={}
    for key,item in results.items():
        f=root/'dynamics'/(key+'.npz');require(item['hash']==sha(f),'wrong trace')
        z[key]=dict(np.load(f))
        require(np.array_equal(z[key]['q'][0],card['q0']),'different start')
        require(abs(item['final_deg']-np.rad2deg(z[key]['q'][-1,-1]))<1e-8,'result drift')
    for name in ('resist','half','quarter','decoupled'):
        require(np.array_equal(z['both']['cmd'],z[name]['cmd']),'command mismatch')
    b=results['both'];idle=results['idle']
    cases=('both','half','quarter','idle','left','short','resist')
    verify=all(results[k]['clean'] and np.isfinite(z[k]['stats']).all() for k in cases)
    check=dict(same_scene=True,same_commands=True,control_replay=b['replay']<=1e-8,contact=b['effect'],
        unilateral_can_close=results['left']['close_deg']>=15,
        counterfactual=results['decoupled']['drift_deg']<=1 and max(results['decoupled']['bilateral_N'])<.001 and
        results['short']['close_deg']<15 and results['resist']['close_deg']<15)
    physical=dict(assembly_verified=True,finite_and_bounded=bool(verify and check['control_replay']),
        passive_verified=bool(idle['drift_deg']<=1 and idle['chassis_displacement_mm']<=1 and max(idle['bilateral_N'])<.001),
        initial_overlap_mm=b['overlap_mm'],penetration_mm=max(results[k]['penetration_mm'] for k in cases),
        step_delta_mm=results['half']['delta_mm'],step_delta_deg=results['half']['delta_deg'],free_drift_deg=idle['drift_deg'])
    # Unknown equipment and contact-pair truth are deliberately left missing.
    r=root/'blind';review_packet(root)
    verdict=read(r/'verdict.json');score=review.score(verdict)
    require(bool(verdict['passed'])==bool(score['passed']),'rubric inconsistency')
    receipt=read(root/'play/receipt.json');states=read(root/'play/states.json')
    require(states['trace']==b['hash'] and states['scene']==run['scene'] and states['visual']==card['files']['render/final.blend'],'render drift')
    require(sha(root/'play/states.json')==read(root/'play/job.json')['state_hash'],'state drift')
    for a in receipt:
        require(sha(root/'play'/a['file'])==a['sha'] and a['pose_error']<=2e-6,'render mismatch')
    cams=read(root/'review_cameras.json');ids=[v['frame']for v in cams]
    require(ids==read(root/'raw/plan.json')['rounds'][0],'changed view selection')
    for i,v in enumerate(cams,1):
        a=next(x for x in receipt if x['file']==f'view{i}.png')
        require(a['index']==0 and not a['rig_visible'] and np.allclose(a['camera'],np.array(v['c2w'])@np.diag([1,-1,-1,1]),atol=1e-6),'view moved')
        require(sha(r/f'r{i}.png')==read(root/'raw/receipt.json')['media'][0]['files'][f"held/0_{v['frame']}.png"],'reference drift')
    visual=dict(fit_frames=[0],frames=[dict(frame=i) for i in ids],blind_review_pass=bool(score['passed']))
    if (r/'points.json').exists():
        points=read(r/'points.json');err=[]
        for t in points:
            if t['candidate'] is None:continue
            x,y=np.array([t['ref'],t['candidate']],float)
            require(1<=t['view']<=len(ids) and (np.minimum(x,y)>=0).all() and (np.maximum(x,y)<cams[t['view']-1]['size']).all(),'point bounds')
            err.append(float(np.linalg.norm(x-y)))
        if err:visual.update(median_px=float(np.median(err)),p90_px=float(np.percentile(err,90)),valid_fraction=len(err)/len(points),points=len(err))
    from evidence import supplement
    extra=supplement(root,run['scene'],visual,physical,z['both'])
    v=gates.visual(visual,policy['visual']);p=gates.physical(physical,policy['physical'],'hinge')
    body=dict(scene=run['scene'],review={f.name:sha(f)for f in r.iterdir()if f.is_file()},policy=protocol['policy'],
        score=score,visual=v,physical=p,engineering=check,admitted=bool(v['status']==p['status']=='PASS' and check['contact'] and check['counterfactual']))
    body['external']=extra
    dump(root/'decision.json',body)
    print(score,v['status'],p['status'],check)
    return body
if __name__=='__main__':audit(Path(sys.argv[1]))

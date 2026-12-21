"""Combine blind appearance, registered geometry and measured physics. Missing proof blocks."""
import tempfile
from pathlib import Path
import numpy as np
from review import ROOT,inspect_packet,read,save,score,sha,need,validate
import gates,lab

def geometry(case,binding,blind):
    import cv2
    job=validate(case)
    frames=[dict(frame=x['frame']) for x in binding['views']]
    report=dict(frames=frames,fit_frames=job['train'],blind_review_pass=blind['passed'])
    root=case/'evidence'
    if not (root/'geometry.json').exists():return report
    geo=read(root/'geometry.json')
    need(geo['trace']==binding['trace'] and geo['reviewer'].strip(),'annotation drift')
    gates.check_hashes(root,geo['files'])
    report.update(coverage=geo['coverage'],appearance_pass=geo['appearance_pass'])
    errors=[];planned=0
    for i,(e,b,r) in enumerate(zip(geo['views'],binding['views'],frames,strict=True),1):
        need(e['frame']==b['frame'] and e['reference']==b['reference'] and e['candidate']==b['candidate'],'pair drift')
        x=cv2.imread(str(case/'refs'/f'r{i}.png'))
        y=cv2.imread(str(case/'render'/f'c{i}.png'))
        def mask(file):
            need(file in geo['files'],'unbound annotation')
            m=cv2.imread(str(lab.local(root,file)),cv2.IMREAD_GRAYSCALE)
            need(m is not None and m.shape==x.shape[:2] and m.max()>0,'mask size or empty')
            return m>0
        bg=mask(e['static_background'])
        r['background_mae']=float(cv2.absdiff(x,y)[bg].mean())
        values=[]
        for left,right in e['full_masks']:
            L,R=mask(left),mask(right)
            values.append(float((L&R).sum()/(L|R).sum()))
        need(values and e['landmarks'],'missing asset masks or landmarks')
        r['full_mask_iou']=min(values)
        for pair in e['landmarks']:
            planned+=1
            if pair is None:continue
            z=np.asarray(pair,float)
            need(z.shape==(2,2) and (z>=0).all() and (z<x.shape[1::-1]).all(),'point bounds')
            errors.append(float(np.linalg.norm(z[0]-z[1])))
    report.update(points=len(errors),valid_fraction=len(errors)/planned)
    if errors:report.update(median_px=float(np.median(errors)),p90_px=float(np.percentile(errors,90)))
    return report

def physical(case,binding,policy):
    root=case/'evidence'
    data={};kind='unknown'
    if (root/'world.json').exists():
        world=read(root/'world.json')
        need(world['asset']==binding['asset'] and world['trace']==binding['trace'] and world['reviewer'].strip(),'world drift')
        gates.check_hashes(root,world['files'])
        kind=world['kind']
        need(kind in ('sheet','hinge','slide'),'unsupported assembly')
        data=world['metrics']
        # External full-world audit is still required after each known-input calibration.
        with tempfile.TemporaryDirectory() as tmp:
            for model in (['slide','hinge'] if kind=='hinge' else ['slide']):
                spec=root/model/'lab.json'
                need(read(spec)['model']==model,'wrong instrument protocol')
                proposal=Path(tmp)/model
                lab.stage(spec,spec.parent/'output',case/'render/final.blend',proposal)
                need(world['calibrations'][model]==read(proposal),'mismatched parameter proposal')
        if kind=='sheet':
            # A rigid slider cannot establish interlayer friction, bending and release.
            data['parameter_evidence']=False
    return gates.physical(data,policy,kind)

def audit(cases,dest,result):
    binding=inspect_packet(cases,dest)
    names=['audit.md','scores.json','reference.md','verdict.json','rubric.md']
    need(all((dest/n).is_file() and (dest/n).stat().st_size for n in names),'missing independent review')
    verdict=read(dest/'verdict.json')
    need(set(verdict)==set(binding),'case mismatch')
    policy=read(ROOT/'policy.json')
    out=dict(policy=sha(ROOT/'policy.json'),review={n:sha(dest/n)for n in names},cases={})
    for i,case in enumerate(cases):
        name=chr(88-i);bundle=binding[name]
        need(len(verdict[name]['views'])==len(bundle['views']),'incomplete grade')
        blind=score(verdict[name])
        v=gates.visual(geometry(case,bundle,blind),policy['visual'])
        p=physical(case,bundle,policy['physical'])
        ok=blind['passed'] and v['status']==p['status']=='PASS'
        out['cases'][name]=dict(binding=bundle,blind=blind,visual=v,physical=p,passed=ok)
        print(name,round(blind['total'],3),v['status'],p['status'])
    out['passed']=all(x['passed'] for x in out['cases'].values())
    save(result,out)
    return out['passed']

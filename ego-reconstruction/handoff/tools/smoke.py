"""Offline smoke checks on synthetic data. No video, model weights, credentials or Blender required."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parent

def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def integrity():
    manifest = json.loads((HERE/'MANIFEST.json').read_text('utf8'))
    for name, digest in manifest['files'].items():
        p=(SRC/name).resolve()
        need(p.is_relative_to(SRC) and p.is_file(),name)
        b=p.read_bytes()
        need(hashlib.sha256(b).hexdigest()==digest,'content drift '+name)
    print('Verified',len(manifest['files']),'source and document hashes',flush=True)

def run(*args, cwd, extra=None, fail=False):
    env=os.environ.copy()
    for key in ('EGO_R25','PYTHONPATH','PYTHONOPTIMIZE','C'):
        env.pop(key,None)
    env.update(extra or {})
    p=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=cwd,env=env,
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
    need((p.returncode!=0)==fail,p.stdout[-2500:])
    return p.stdout

def write(p, obj):
    p.write_text(json.dumps(obj,ensure_ascii=False),'utf8')

def bottle(tmp):
    # Parallel stereo pair, a 64 mm baseline, no real calibration or saved annotations.
    for d in ('agent','evidence'): (tmp/d).mkdir()
    pose=lambda x:[0,x,0,0,0,0,0,1]
    write(tmp/'evidence/calibration.json',dict(T={'left':[pose(0)],'right':[pose(.064)]},
        K={k:[400,0,320,0,400,240,0,0,1]for k in ('left','right')}, reserved=[0]))
    write(tmp/'agent/observe.json',{})
    code="""from bottles import *
X=np.array([[.12,.06,1.2],[-.03,.02,.7],[.01,.07,2.]])
L,R=[proj(projection(0,s),X)for s in ('left','right')]
np.testing.assert_allclose(stereo(0,L,R),X,atol=1e-6)
np.testing.assert_allclose(ray(0,L[:1],2,1.2),X[:1],atol=1e-6)
for lying in (0,1):
    Q=axes([0,0,.27,lying])
    np.testing.assert_allclose(Q.T@Q,np.eye(3),atol=1e-7)
    assert abs(np.linalg.det(Q)-1)<1e-7
np.testing.assert_allclose(profile(.21,.041).max(axis=0),[.21,.041])
try:image(0)
except AssertionError:pass
else:raise ValueError('held frame read')
"""
    run('-c',code,cwd=tmp,extra={'PYTHONPATH':str(HERE/'r6/agent'),'C':str(tmp)})
    print('R6 synthetic stereo, profile, transforms and holdout check OK')

def pair(tmp):
    import cv2
    import numpy as np
    script=HERE/'r11/agent/assess.py'
    # Deliberately tiny deterministic test. Synthetic scores exercise the scorer only.
    for d in ('reference','J','Q'):
        (tmp/d).mkdir()
        for view in ('1L','1R','2L','2R'):
            for size,suffix in [(32,''),(16,'_half')] if d=='reference' else [(32,'')]:
                a=np.zeros((size,size,3),np.uint8)
                a[3:10,5:14]=(30,120,180) if d!='Q' else (180,120,30)
                need(cv2.imwrite(str(tmp/d/(view+suffix+'.jpg')),a),'jpeg')
    keys='EGSMRX'
    (tmp/'ref.md').write_text('Synthetic fixture. No real observations.','utf8')
    write(tmp/'reference/frames.json',dict(indices=[1,5]))
    (tmp/'ref.tsv').write_text(''.join(f'{k}1\t{k}\t3\t1111\tfixture {k}\n'for k in keys),'utf8')
    run(script,'lock',cwd=tmp)
    (tmp/'review.md').write_text('Synthetic unit test, not an independent review.','utf8')
    for code in 'JQ':
        write(tmp/(code+'.json'),dict(sufficient=True,major=[],extra=[],reason='fixture'))
        (tmp/(code+'.tsv')).write_text(''.join(k+'1\t'+('1111'if k=='M'and code=='Q'else '2222')+'\tfixture\n'for k in keys),'utf8')
    result=json.loads(run(script,'finish',cwd=tmp))
    need(result['winner']=='J' and result['J']['pass'] and not result['Q']['pass'],'R11 material veto')
    need(result['Q']['total']>85,'weak test case')
    (tmp/'ref.md').write_text('tampered','utf8')
    bad=run(script,'preview',cwd=tmp,fail=True)
    need('AssertionError' in bad,'expected seal rejection')
    print('R11 synthetic J/Q scoring, hard veto and reference tamper rejection OK')

def wiring():
    sys.path.insert(0,str(SRC))
    import gates
    p=json.loads((SRC/'policy.json').read_text('utf8'))
    v=dict(fit_frames=[0,1],frames=[dict(frame=i)for i in (103,199,287)],blind_review_pass=True,
           median_px=0.,p90_px=0.,points=999,valid_fraction=1.0)
    h=dict(assembly_verified=True,finite_and_bounded=True,passive_verified=True,initial_overlap_mm=0.,
        penetration_mm=0.,step_delta_mm=0.,step_delta_deg=0.,free_drift_deg=0.)
    def check(v,h):
        return [gates.visual(v,p['visual'])['status'],gates.physical(h,p['physical'],'hinge')['status']]
    need(check(v,h)==['BLOCK','BLOCK'],'missing fields passed')
    # Numbers are invented solely for the positive interface test.
    v.update(appearance_pass=True,coverage=1.,frames=[dict(i,full_mask_iou=1.,background_mae=0.) for i in v['frames']])
    h.update(contacts_verified=True,parameter_evidence=True,independent_response=True,observed=[1.,2.,3.],
             simulated=[1.,2.,3.],normalization_si=1.,observable='fixture',unit='rad')
    need(check(v,h)==['PASS','PASS'],'complete synthetic fixture')
    print('Synthetic gate input contract OK. This is not a scene pass.')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--integrity-only',action='store_true')
    args=ap.parse_args()
    integrity()
    if args.integrity_only:return
    with TemporaryDirectory() as a, TemporaryDirectory() as b:
        bottle(Path(a))
        pair(Path(b))
        for r in ['r26','r27']:
            print(run(SRC/r/('test_'+r+'.py'),'-v',cwd=Path(a))[-120:])
        wiring()
    print('All public smoke checks passed. No end-to-end scene was trained or released.')
if __name__=='__main__':main()

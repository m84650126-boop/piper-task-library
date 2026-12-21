"""DFKI ablation. Diagnose incompatible trials before fitting a nonnegative pooled model."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from review import read,save,sha,need
import lab

def estimate(file,out):
    r=lab.validate(file)
    need(r['kind']=='benchmark' and r['model']=='hinge','benchmark only')
    fit=lab.fit(file,out)
    groups=[];detail=[];kept=[]
    for row in r['trials']:
        if row['split']!='fit':continue
        a=lab.trace(file,r,row)
        X,y=lab.design(r,a)
        p,u,cond=lab.solve([(X,y)])
        err=float(np.linalg.norm(y-X@u)/np.linalg.norm(y))
        diag=dict(trial=row['id'],samples=len(a),median_dt=np.median(np.diff(a[:,0])),unconstrained=u.tolist(),
            normalized_residual=err,condition=cond,peak_abs_load=np.max(abs(a[:,3])))
        # Trial audit applies only to training records. Do not infer the cause of a sensor mismatch.
        ok=bool(u[0]>0 and u[1]>0 and err<.40 and cond<100)
        diag['consistent']=ok;detail.append(diag)
        if ok:groups.append((X,y));kept.append(row['id'])
    need(len(groups)>=2,'insufficient consistent trials')
    p,raw,cond=lab.solve(groups)
    def residual(u,gg=groups):
        return np.concatenate([(X@u-y)/np.sqrt(len(y))/max(.1,np.sqrt(np.mean(y*y))) for X,y in gg])
    def robust(gg):
        return least_squares(lambda u:residual(u,gg),p,loss='soft_l1',f_scale=.03,bounds=(0,np.inf),xtol=1e-12).x
    params=robust(groups)
    intervals=np.percentile([robust([groups[j] for j in sel]) for sel in np.random.default_rng(25).integers(len(groups),size=(300,len(groups)))],[2.5,97.5],axis=0).T
    keys=lab.KEYS['hinge']
    save(out/'consistency.json',dict(groups=detail,initial=fit['parameters'],kept=kept,policy='training only, positive inertia and gravity, condition <100, relative residual <0.40',regression_only=True))
    alt=out/'robust';alt.mkdir()
    fit.update(parameters=dict(zip(keys,params.tolist())),interval95=dict(zip(keys,intervals.tolist())),
        fit_ids=kept,condition=cond,unconstrained=raw.tolist(),positive=bool((params>0).all()),kind='benchmark',
        warning='R24 scales and test IDs frozen. Two compatible records are insufficient to calibrate. Trial bootstrap is diagnostic only.')
    save(alt/'fit.json',fit)
    print('diagnostic',fit['parameters'],flush=True)
    for engine in ('scipy','newton'):
        v=lab.evaluate(file,alt,engine)
        need(not v['eligible'],'no benchmark release')
if __name__=='__main__': estimate(*map(Path,sys.argv[1:]))

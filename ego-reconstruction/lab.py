"""Known-input identification. Keep records and trials independent of image tracking."""
import hashlib, csv, tempfile
from pathlib import Path
import numpy as np
from scipy.optimize import nnls
from scipy.integrate import solve_ivp
from review import ROOT,read,save,sha,need

KEYS={'slide':['mass_kg','mu_k','damping_Ns_m'],
      'hinge':['inertia_kg_m2','gravity_Nm','drag_Nm','damping_Nms_rad']}
def fingerprint(x):
    return hashlib.sha256(np.ascontiguousarray(x,dtype='<f8').tobytes()).hexdigest()
def local(root,rel):
    p=(root/rel).resolve()
    need(p.is_file() and p.is_relative_to(root.resolve()),'evidence path')
    return p
def validate(file):
    r=read(file)
    need(r['model']in KEYS and r['kind']in ('controlled','benchmark','synthetic'),'unsupported model')
    need(r['drive'] in ('load_cell','motor_torque','force_transducer') and r['free_of_hand_contact'] is True,'unmeasured effort')
    need((r['drive']=='motor_torque')==(r['model']=='hinge'),'wrong load units')
    need(r['units']=='SI' and r['phase']in ('down','horizontal') and r['subject'].strip(),'model convention')
    need(len(r['asset_sha256'])==64 and all(c in 'abcdef0123456789'for c in r['asset_sha256']),'missing target binding')
    if r['kind']=='controlled':
        need(len([x for x in r['trials'] if x['split']=='test'])>=3,'three controlled test records')
        p=local(file.parent,r['instrument_file'])
        need(sha(p)==r['instrument_sha256'],'calibration digest')
        cert=read(p)
        need(cert['drive']==r['drive'] and cert['serial'] and cert['operator'] and cert['calibrated_at'] and cert['tare_verified'] is True and cert['time_sync_verified'] is True,'unverified instrumentation')
        need(sha(local(file.parent,cert['record']))==cert['sha256'],'instrument record mismatch')
    seen=set();digests=set();orig=set()
    for t in r['trials']:
        need(t['split'] in ('fit','test') and t['id'] and t['capture'] and t['id'] not in seen and t['capture'] not in orig and t['sha256'] not in digests,'trial reuse')
        seen.add(t['id']);orig.add(t['capture']);digests.add(t['sha256'])
    need(sum(t['split']=='fit'for t in r['trials'])>=3 and sum(t['split']=='test'for t in r['trials'])>=1,'hold out whole trials')
    return r
def trace(file,r,t):
    path=local(file.parent,t['file'])
    need(sha(path)==t['sha256'],'raw evidence changed')
    keys=['time','position','velocity']+(['torque']if r['model']=='hinge'else ['force','normal'])
    with path.open(encoding='utf-8-sig')as f:
        rows=csv.DictReader(f)
        need(rows.fieldnames==keys,'columns '+str(keys))
        a=np.asarray([[float(row[key])for key in keys]for row in rows],float)
    need(len(a)>=20 and np.isfinite(a).all() and np.min(np.diff(a[:,0]))>0,'bad samples')
    if r['model']=='slide':need(a[:,4].min()>0,'missing positive normal force')
    a[:,0]-=a[0,0]
    return a
def design(r,a):
    # Integral balance over non-overlapping intervals avoids differentiating noisy encoder samples.
    t,q,v,f=a[:,:4].T
    sign_basis=np.clip(v/.025,-1,1)
    x=[];y=[];i=0
    while i<len(t)-1:
        j=np.searchsorted(t,t[i]+.10)
        if j>=len(t):break
        s=slice(i,j+1);duration=t[j]-t[i]
        def avg(val):return np.trapezoid(val[s],t[s])/duration
        basis=[(v[j]-v[i])/duration]
        sign=sign_basis
        if r['model']=='hinge':
            basis.extend([avg(np.sin(q)if r['phase']=='down'else np.cos(q)),avg(sign)])
        else:basis.append(avg(a[:,4]*sign))
        basis.append(avg(v))
        x.append(basis);y.append(avg(f));i=j
    need(len(x)>=6,'record too short')
    return np.array(x),np.array(y)
def solve(groups):
    # Each trial receives equal weight.
    x=np.vstack([a/np.sqrt(len(a)) for a,b in groups])
    y=np.concatenate([b/np.sqrt(len(b)) for a,b in groups])
    norm=np.linalg.norm(x,axis=0)
    need(np.min(norm)>1e-8 and np.linalg.matrix_rank(x)==x.shape[1] and np.linalg.cond(x/norm)<1e3,'rank or excitation')
    raw=np.linalg.lstsq(x,y,rcond=None)[0];p=nnls(x/norm,y)[0]/norm
    return p,raw,float(np.linalg.cond(x/norm))
def compatibility(data):
    """Independent train-only consistency diagnosis. Never drop a target trial silently."""
    rows=[]
    for X,y in data:
        if np.linalg.matrix_rank(X)<X.shape[1]:
            rows.append(dict(ok=False,reason='individual trial is rank deficient'))
            continue
        p=np.linalg.lstsq(X,y,rcond=None)[0]
        residual=float(np.linalg.norm(y-X@p)/max(np.linalg.norm(y),1e-10))
        rows.append(dict(raw=p.tolist(),relative_residual=residual,ok=bool(residual<=.4 and p[0]>0 and p[1]>0)))
    return rows

def fit(file,out):
    r=validate(file);out.mkdir(exist_ok=False,parents=True)
    rows=[t for t in r['trials'] if t['split']=='fit']
    samples=[trace(file,r,t)for t in rows]
    seen=[fingerprint(a[:,:4])for a in samples]
    need(len(set(seen))==len(seen),'numeric duplicate fit')
    data=[design(r,a)for a in samples];v=np.concatenate([a[:,2]for a in samples])
    need(v.min()<-.05 and v.max()>.05,'must excite both directions')
    p,raw,cond=solve(data)
    need(p[0]>1e-7,'nonpositive mass or inertia')
    bootstrap=[];rng=np.random.default_rng(2401)
    for _ in range(300):
        try:bootstrap.append(solve([data[i]for i in rng.integers(len(data),size=len(data))])[0])
        except (ValueError,RuntimeError):continue
    need(len(bootstrap)>=200,'unstable resampling')
    def scale(col):
        return float(np.sqrt(np.mean([np.mean((a[:,col]-a[0,col])**2)for a in samples])))
    scales=[scale(1),scale(2)]
    need(min(scales)>1e-6,'no motion')
    positive=bool((raw>0).all() and (p>1e-8).all())
    diag=compatibility(data)
    result=dict(compatibility=diag,consistent=all(x['ok'] for x in diag),spec=sha(file),asset=r['asset_sha256'],subject=r['subject'],fit_ids=[t['id']for t in rows],numerical=seen,
        model=r['model'],kind=r['kind'],drive=r['drive'],condition=cond,normalization=scales,
        parameters=dict(zip(KEYS[r['model']],p.tolist())),unconstrained=raw.tolist(),positive=positive,
        interval95=dict(zip(KEYS[r['model']],np.percentile(bootstrap,[2.5,97.5],axis=0).T.tolist())),
        resamples=len(bootstrap),warning='trial bootstrap, conditional on model and calibration; few trials do not give calibrated coverage')
    save(out/'fit.json',result)
    print('fit',result['parameters'],'unconstrained',raw.tolist(),'physical',positive)
    return result
def forward(r,p,t,initial,load,normal):
    # The solver receives only initial q,v and recorded external commands, never later positions.
    def step(s,y):
        q,v=y;f=np.interp(s,t,load)
        if r['model']=='hinge':
            f-=p[1]*(np.sin(q)if r['phase']=='down'else np.cos(q))
            drag=p[2]
        else:drag=p[1]*np.interp(s,t,normal)
        return v,(f-drag*np.clip(v/.025,-1,1)-p[-1]*v)/p[0]
    sol=solve_ivp(step,(0,t[-1]),initial,t_eval=t,rtol=2e-5,atol=1e-7,max_step=.01)
    need(sol.success and len(sol.t)==len(t)and np.isfinite(sol.y).all(),'forward failed')
    return sol.y.T
def evaluate(file,out,engine='scipy'):
    r=validate(file);f=read(out/'fit.json')
    need(f['spec']==sha(file) and f['asset']==r['asset_sha256'],'fit drift')
    need(engine in ('scipy','newton'),'engine')
    p=[f['parameters'][key] for key in KEYS[r['model']]];seen=set(f['numerical']);results=[]
    if engine=='newton':from newton_probe import forward as run
    else:run=forward
    for i,t in enumerate(r['trials']):
        if t['split']!='test':continue
        a=trace(file,r,t);finger=fingerprint(a[:,:4])
        need(finger not in seen,'numeric leakage');seen.add(finger)
        time,q,v,effort=a[:,:4].T;normal=a[:,4] if r['model']=='slide'else np.ones(len(a))
        pred=run(r,p,time,a[0,1:3].copy(),effort,normal)
        err=np.sqrt(np.mean((pred[1:]-a[1:,1:3])**2,axis=0))/f['normalization']
        payload=out/f'holdout_{engine}_{i}.npz'
        need(not payload.exists(),'do not overwrite test')
        np.savez_compressed(payload,record=a,simulated=pred)
        results.append(dict(trial=t['id'],samples=len(pred)-1,measured=sha(local(file.parent,t['file'])),trace=sha(payload),path=payload.name,
            command=fingerprint(np.c_[time,effort,normal]),position_nrmse=float(err[0]),velocity_nrmse=float(err[1])))
    threshold=read(ROOT/'policy.json')['physical']['max_response_nrmse']
    numeric=all(0<=t['position_nrmse']<=threshold and 0<=t['velocity_nrmse']<=threshold for t in results)
    resolved=all(0<lo<=hi and hi-lo<=2*f['parameters'][key] for key,(lo,hi) in f['interval95'].items())
    verdict=dict(fit=sha(out/'fit.json'),engine=engine,tests=results,threshold=threshold,agreement=numeric,intervals_resolved=resolved,
        eligible=bool(r['kind']=='controlled'and engine=='newton'and numeric and resolved and f.get('consistent',False) and f['positive'] and len(results)>=3),scene_pass=False)
    save(out/(engine+'.json'),verdict)
    print(engine,'test',[(t['trial'],round(t['position_nrmse'],4),round(t['velocity_nrmse'],4))for t in results])
    return verdict
def stage(file,out,asset,target):
    r=validate(file);f=read(out/'fit.json');test=read(out/'newton.json')
    need(sha(asset)==r['asset_sha256']==f['asset'] and sha(file)==f['spec'] and sha(out/'fit.json')==test['fit'],'binding')
    need(r['kind']=='controlled'and test['eligible'] and test['engine']=='newton' and f['positive'] and len(test['tests'])>=3,'no controlled validation')
    need({x['trial']for x in test['tests']}=={t['id']for t in r['trials']if t['split']=='test'},'holdout set changed')
    with tempfile.TemporaryDirectory() as tmp:
        fresh=Path(tmp)/'rerun'
        check=fit(file,fresh)
        need(check==f,'fit changed')
        replay=evaluate(file,fresh,'newton')
        need(replay['eligible'] and test['threshold']==replay['threshold'],'independent replay failed')
        for v,c in zip(test['tests'],replay['tests'],strict=True):
            need(v['trial']==c['trial'] and v['command']==c['command'],'command changed')
            with np.load(local(fresh,c['path'])) as true, np.load(local(out,v['path'])) as old:
                need(np.array_equal(true['simulated'],old['simulated']),'prediction changed')
    for v in test['tests']:
        need(sha(local(out,v['path']))==v['trace'],'replay drift')
        a=np.load(local(out,v['path']));obs=trace(file,r,next(t for t in r['trials']if t['id']==v['trial']))
        need(np.array_equal(obs,a['record']),'observations changed')
        error=np.sqrt(np.mean((a['simulated'][1:]-obs[1:,1:3])**2,axis=0))/f['normalization']
        need(np.all(error<=.15),'replay failed')
    save(target,dict(subject=r['subject'],spec=sha(file),instrument=r['instrument_sha256'],model=f['model'],asset=f['asset'],parameters=f['parameters'],interval95=f['interval95'],independent=sha(out/'newton.json'),status='STAGED_ONLY',scene_pass=False))
def seal(session,asset):
    """Freeze the acquisition log and raw data before fitting. Keep original instrument record."""
    root=session.parent
    spec=read(session)
    need(spec['kind']=='controlled' and spec['free_of_hand_contact'] is True,'controlled trials only')
    cert=read(local(root,spec['instrument_file']))
    cert['sha256']=sha(local(root,cert['record']))
    save(root/'verified_instrument.json',cert)
    spec.update(instrument_file='verified_instrument.json',instrument_sha256=sha(root/'verified_instrument.json'),
                asset_sha256=sha(asset),session_sha256=sha(session))
    for trial in spec['trials']:
        trial['sha256']=sha(local(root,trial['file']))
    file=root/'lab.json'
    save(file,spec)
    validate(file)
    print('Sealed',file,sha(file))

def calibrate(file,asset,out):
    need(sha(asset)==validate(file)['asset_sha256'],'wrong target')
    fit(file,out)
    evaluate(file,out,'scipy')
    result=evaluate(file,out,'newton')
    if result['eligible']:
        stage(file,out,asset,out/'proposal.json')
        return True
    print('BLOCK: no staged parameters')
    return False

def dfki(root):
    rows=read(ROOT/'dfki.json')
    for t in rows:
        t['id']=t['capture']=Path(t['file']).stem
    save(root/'lab.json',dict(asset_sha256=sha(ROOT/'dfki.json'),subject='DFKI public pendulum, not an EGO target',drive='motor_torque',free_of_hand_contact=True,units='SI',phase='down',kind='benchmark',model='hinge',trials=rows))

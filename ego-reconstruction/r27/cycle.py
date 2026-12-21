"""Two-phase independent-review protocol. Never use held pixels or positions for training."""
from boot import *
import subprocess,concurrent.futures,shutil
import review,gates
from studio import stage
from packet import package
from views import render,reveal
from collections import Counter
from video import Run

def freeze(k):
    r=Run('all');out=Path('round%d'%k);folder=out/'visual';folder.mkdir(exist_ok=True,parents=True)
    ids=r.job['rounds'][k-1]
    require(set(ids).isdisjoint(r.train) and len(ids)==3,'split')
    for j,i in enumerate(ids,1):
        src=Path(f'all/held/0_{i}.png');dst=folder/f'r{j}.png'
        if not dst.exists():shutil.copyfile(src,dst)
        require(sha(src)==sha(dst),'input reuse')
    if not (folder/'rubric.md').exists():shutil.copyfile(UP/'rubric.md',folder/'rubric.md')
    return out
def score(out):
    r=out/'visual';v=read(r/'verdict.json')
    a=read(r/'points.json')
    errors=[np.linalg.norm(np.subtract(i['ref'],i['candidate']))for i in a if i['candidate'] is not None]
    return dict(blind=review.score(v),points=len(errors),planned=len(a),median_px=float(np.median(errors)),p90_px=float(np.percentile(errors,90)),valid_fraction=len(errors)/len(a))
def propose(prev):
    vv=score(prev);s=read(prev/'sim/active.json');p=read(prev/'policy.json')
    m=read(prev/'motion/verdict.json')
    require(sha(prev/'scene.json')==s['scene'],'mismatch')
    p['changes']=[]
    cv=p['controller']
    if not s['clean'] or not s['travel_ok'] or not m['travel']:
        if not cv.get('clearance'):
            cv.update(clearance=.056,slow=1.22,offset=.014)
            p['changes'].append('clear opposing surface at handoff, reduce speed and increase press offset')
        else:
            cv.update(clearance=.063,slow=1.38,offset=.021)
            if any('pad' in pair for pair in s['incidents']):cv.update(gap=.00025)
            p['changes'].append('increase housing clearance and reduce free jaw travel before re-contact')
    if vv['median_px']>8 or vv['p90_px']>16 or vv['valid_fraction']<.9:
        if not p.get('geometry'):
            p.update(geometry=True)
            p['changes'].append('refit planar bounds from training silhouette')
        else:
            p.update(multiview=True)
            p['changes'].append('multi-view curve registration on the support wall')
    if not s['clean'] and not p['changes']:
        cv.update(clearance=.061,offset=.016)
        p['changes'].append('increase chassis and gripper housing separation')
    if not vv['blind']['passed']:p['ev']=p.get('ev',0)-.1
    p['previous']={'visual':sha(prev/'visual/verdict.json'),'motion':sha(prev/'motion/verdict.json'),'trace':s['trace'],'diagnostics':vv}
    return p
def worker(out,script,*args):
    log=out/('_'.join((script,*args))+'.log')
    with log.open('w',encoding='utf8')as f:
        subprocess.run([sys.executable,'-B','-X','utf8',str(MOD/(script+'.py')),str(out),*args],stdout=f,stderr=subprocess.STDOUT,check=True)
def run(k,priv):
    out=freeze(k)
    require((out/'visual/reference.md').exists(),'await independent reference')
    require(not (out/'scene.json').exists(),'frozen round')
    if k==1:p=dict(controller=dict(preload=6.5,bias=-.001,lever=.16,regrip=[29],roll=.42,theta=52,transfer=True),geometry=False,ev=0)
    else:p=propose(Path('round%d'%(k-1)))
    dump(out/'policy.json',p)
    stage(out,p,priv)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
        view=pool.submit(worker,out,'views',str(k))
        worker(out,'experiment','active')
        others=[pool.submit(worker,out,'experiment',key)for key in ['half','decoupled','idle']]
        view.result()
        worker(out,'bridge')
        for f in others:f.result()
    package(out)
    print('Await new anonymous reviews',k)
if __name__=='__main__':
    task=sys.argv[1];k=int(sys.argv[2])
    if task=='run':run(k,Path(sys.argv[3]))
    if task=='freeze':freeze(k)
    if task=='score':print(score(Path('round%d'%k)))

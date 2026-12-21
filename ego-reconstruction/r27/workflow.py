"""Portable staged workflow. No credentials, remote inference, or reviewer impersonation."""
from boot import *
from video import decode,Run,split
from cycle import freeze,run
from audit27 import audit
from confirm import confirm
from agent import blender
def plan(priv):
    job=read(priv/'input.json')
    for item in [*job['media'],job['calibration']]:
        path=(priv/item['file']).resolve()
        require(sha(path)==item['sha256'],'media or calibration changed')
        item['file']=str(path)
    job['history']+=sum(job['rounds'],[])
    job['rounds']=rules['rounds']
    job['train']=sorted(set(range(job['length']))-set(sum(job['rounds'],[])))
    require(job['length']==317 and len(job['media'])==2,'current episode adapter')
    split(job)
    return job
def prepare(priv,source):
    from build import build
    from observe import clock,scan
    require(not Path('all').exists(),'new run directory required')
    j=plan(priv)
    dump('plan.json',j);decode(Path('plan.json'),Path('all'))
    build(Path('prototype'))
    if source:
        import subprocess
        dump('timing.json',clock(source,j['length']))
        subprocess.run([os.getenv('EGO_HAND_PYTHON',sys.executable),'-B',str(MOD/'handlog.py'),str(source)],check=True)
        scan('all','timing.json')
    freeze(1)
def resume(priv):
    from inference import infer
    from slide import analyse
    from depth_check import check
    for k in range(1,len(rules['rounds'])+1):
        out=freeze(k)
        if not (out/'visual/reference.md').exists():return ('freeze_reference',k)
        ref=sha(out/'visual/reference.md')
        if not (out/'scene.json').exists():
            dump(out/'freeze.json',dict(reference=ref,protocol=sha(MOD/'rules.json')))
            run(k,priv)
        if (out/'freeze.json').exists():require(read(out/'freeze.json')==dict(reference=ref,protocol=sha(MOD/'rules.json')),'reference drift')
        require((out/'key.json').exists(),'incomplete round, inspect subprocess logs')
        if not (out/'replay.json').exists():confirm(out)
        if Path('hands.npz').exists() and not Path('inference.json').exists():infer(out)
        if Path('timing.json').exists() and not Path('translation.json').exists():analyse(out)
        if Path('translation.json').exists() and not Path('depth_check.json').exists():check(out)
        if not all((out/name).exists() for name in ('visual/verdict.json','visual/points.json','motion/verdict.json')):return ('blind_reviews',k)
        result=audit(k)
        if result['eligible']:return ('pass',k)
    return ('holdouts_exhausted',k)
if __name__=='__main__':
    mode=sys.argv[1];arg=Path(sys.argv[2]).resolve()
    if mode=='prepare':prepare(arg,Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)
    elif mode=='resume':print(resume(arg))
    elif mode=='movie':blender(str(MOD/'playback.py'),arg/'play/job.json')
    else:raise ValueError('prepare, resume or movie')

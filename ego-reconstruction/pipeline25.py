"""R25 video-to-scene run. Never publish a run directory."""
import argparse,sys,shutil
from pathlib import Path
from video import decode,Run
from review import need,sha,save,read,validate,verify
from agent import blender

def rebuild(run,profile,version,out,seed=None,sparse=None):
    out=out.resolve()
    (out/'render').mkdir(exist_ok=False,parents=True)
    target=out/'render/final.blend'
    frames=run.job['rounds'][version-1]
    if profile in ('hinge','stack'):
        from tracks import fit,pose
        C,track=fit(run,profile,version)
        if (version>=2 or seed is None) and profile=='hinge':
            from appearance import wood
            wood(run,C,out)
        save(out/'tracks.json',{str(i):T.tolist()for i,T in track.items()})
        views=[]
        for i in frames:
            local,src=pose(track,i,profile,version)
            if seed is None and profile=='hinge':local.pop('Hinge axis')
            views.append(dict(**run.view(i,C[i]),local_rigid=local,pose_sources=src))
        if seed is None:
            from completion import geometry
            support=geometry(run,C,profile)
            save(out/'build.json',dict(profile=profile,version=version,source=sha(run.root/'receipt.json'),support=support,tracks=sha(out/'tracks.json')))
            blender('generate_worker.py',out/'build.json')
        else:
            save(out/'build.json',dict(profile=profile,version=version,seed=str(seed.resolve()),source=sha(seed),tracks=sha(out/'tracks.json')))
            blender('asset_worker.py',out/'build.json')
            need(sha(seed)==read(out/'build.json')['source'],'seed changed')
    elif profile=='factory':
        from factory import build
        views=build(run,frames,version,out,sparse)
    else:
        from raw import build
        views=build(run,frames,version,out)
    run.make(version,views,out,target)
    validate(out)
    blender('cycles_worker.py',out/'render/job.json')
    save(out/'check.json',verify(out))
    print('Ready for independent review',out,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('profile',choices=['hinge','stack','factory','auto'])
    p.add_argument('cache',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--decode',type=Path);p.add_argument('--seed',type=Path);p.add_argument('--sparse',type=Path)
    p.add_argument('--round',type=int,default=1)
    a=p.parse_args()
    if a.decode:decode(a.decode,a.cache)
    run=Run(a.cache)
    need(1<=a.round<=len(run.job['rounds']),'round')
    rebuild(run,a.profile,a.round,a.output,a.seed,a.sparse)

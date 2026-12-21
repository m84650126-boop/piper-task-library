"""R25 audit and calibration driver. Run python agent.py -h."""
from pathlib import Path
import os, sys, argparse, subprocess, shutil
from review import ROOT,need,validate,packet,sha,read

def blender(worker,arg):
    env=os.environ.copy()
    exe=env.get('EGO_BPY_PYTHON')
    if exe:
        prefix=[exe,'-B','-X','utf8']
        if 'EGO_BPY_PATH' in env:env['PYTHONPATH']=env['EGO_BPY_PATH']
        cmd=prefix+[str(ROOT/worker)]
    else:
        cmd=[env.get('BLENDER','blender'),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/worker),'--']
    subprocess.run(cmd+[str(arg.resolve())],env=env,check=True,cwd=arg.resolve().parent)

def build(spec,out):
    import rebuild
    rebuild.build(spec,out)
    blender('mesh_worker.py',out)
    validate(out)

def render(cases,out):
    out.mkdir(exist_ok=False,parents=True)
    roots=[]
    for i,src in enumerate(cases):
        dest=out/f'case{i}'
        folder=dest/'render'
        folder.mkdir(parents=True)
        for name in ['final.blend','job.json']:
            shutil.copyfile(src/'render'/name,folder/name)
        j=validate(dest)
        blender('cycles_worker.py',folder/'job.json')
        roots.append(dest)
    for dest,src in zip(roots,cases,strict=True):
        (dest/'refs').mkdir()
        for name in ['refs.json']+[f'r{i+1}.png' for i in range(len(validate(dest)['views']))]:
            shutil.copyfile(src/'refs'/name,dest/'refs'/name)
    packet(roots,out/'anonymous')
    print('Independent review packet',out/'anonymous')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest='cmd',required=True)
    def add(name,*keys):
        p=cmds.add_parser(name)
        for k in keys:p.add_argument(k,type=Path)
        return p
    add('demo','out').add_argument('--newton',action='store_true')
    add('smoke','out')
    add('build','spec','out')
    add('render','out').add_argument('cases',nargs='+',type=Path)
    add('packet','dest').add_argument('cases',nargs='+',type=Path)
    add('audit','dest','result').add_argument('cases',nargs='+',type=Path)
    add('seal','session','asset')
    add('calibrate','spec','asset','out')
    add('dfki','records')
    add('fit','spec','out')
    add('evaluate','spec','out').add_argument('--engine',choices=['scipy','newton'],default='newton')
    add('stage','spec','out','asset','target')
    a=parser.parse_args()
    if a.cmd=='demo':
        import demo
        demo.run(a.out,a.newton)
    elif a.cmd=='smoke':
        import rebuild
        scene=a.out/'scene'
        build(rebuild.synthetic(a.out/'synth'),scene)
        blender('cycles_worker.py',scene/'render/job.json')
        r=read(scene/'render/trace.json')
        need(len(r['views'])==3 and r['geometry_objects']==2 and r['asset']==sha(scene/'render/final.blend'),'render smoke')
        print('Synthetic Cycles test OK. No blind review.')
    elif a.cmd=='build':build(a.spec,a.out)
    elif a.cmd=='render':render(a.cases,a.out)
    elif a.cmd=='packet':packet(a.cases,a.dest)
    elif a.cmd=='audit':
        from assess import audit
        if not audit(a.cases,a.dest,a.result):sys.exit(2)
    else:
        import lab
        if a.cmd=='seal':lab.seal(a.session,a.asset)
        elif a.cmd=='calibrate':
            if not lab.calibrate(a.spec,a.asset,a.out):sys.exit(2)
        elif a.cmd=='dfki':
            import public_data
            public_data.download(a.records)
            lab.dfki(a.records)
        elif a.cmd=='fit':lab.fit(a.spec,a.out)
        elif a.cmd=='evaluate':lab.evaluate(a.spec,a.out,a.engine)
        elif a.cmd=='stage':lab.stage(a.spec,a.out,a.asset,a.target)
if __name__=='__main__':main()

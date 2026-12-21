"""Verify a separately held input set and prepare a new workspace without copying reviews."""
import argparse, hashlib, json, shutil
from pathlib import Path

HUB = Path(__file__).resolve().parents[1]
def need(ok,msg):
    if not ok: raise ValueError(msg)

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def validate(case, folder):
    checks = read(folder/'inputs.sha256.json')
    need(isinstance(checks,dict) and checks,'empty input manifest')
    for n,h in checks.items():
        p = (folder/n).resolve()
        need(not Path(n).is_absolute() and p.is_relative_to(folder) and p.relative_to(folder).as_posix()==n and
             p.is_file() and p.suffix.lower() in {'.json','.mcap','.blend','.jpg','.stl','.obj','.npz','.h264','.xml'}, 'unexpected path '+n)
        need(sha(p)==h,'digest '+n)
    def require(name,expected=None):
        need(name in checks and (expected is None or checks[name]==expected),name)
    if case=='r6':
        for name in ['protocol','observe','review','review2','review3','select']:
            require('agent/'+name+'.json')
        protocol=read(folder/'agent/protocol.json')
        require('input/source.mcap',protocol['sha256'])
        need(protocol['rubric']==sha(HUB/'r6/evaluation/rubric.md'),'rubric drift')
    elif case=='r11':
        require('input/origins.json')
        require('seed/next.json')
        for k in ('shelf','blanket'):
            require('input/'+k+'.mcap',read(folder/'input/origins.json')[k]['sha256'])
            require('seed/'+k+'/freeze.json')
            require('evidence/'+k+'_findings.json')
            base=read(folder/f'seed/{k}/freeze.json')['sealed']
            for f in ['start.blend','end.blend','spec.json']:
                require(f'results/{k}/base/{f}',base[f'results/{k}/repair/{f}'])
            for kind in ('anonymous','reference'):
                need(sum(n.startswith(f'evidence/{k}_feedback/{kind}/') and n.endswith('_half.jpg') for n in checks)>=2,'regression images')
    else:
        for name in ['input.json','rig.xml','prior.json','checksums.json']:require(name)
        for n,h in read(folder/'checksums.json').items():require(n,h)
        spec=read(folder/'input.json')
        for info in [*spec['media'],spec['calibration']]:require(info['file'],info['sha256'])
    return checks

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',choices=['r6','r11','rig'])
    parser.add_argument('inputs',type=Path,help='Root containing r6, r11 or rig')
    parser.add_argument('--work',type=Path,help='New directory outside the checkout for R6/R11. Omit to check only.')
    a=parser.parse_args()
    folder=(a.inputs/a.case).resolve()
    files=validate(a.case,folder)
    print(a.case,'verified',len(files),'private input files')
    if a.work is None: return
    dest=a.work.resolve()
    need(a.case!='rig','Use the verified rig directory directly with R26/R27')
    need(not dest.exists() and not dest.is_relative_to(HUB.parent) and not dest.is_relative_to(a.inputs.resolve()),'Use a fresh path outside source and input directories')
    dest.mkdir(parents=True,exist_ok=False)
    src=HUB/a.case
    for name in ('agent','evaluation'):
        if (src/name).is_dir():shutil.copytree(src/name,dest/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name,h in files.items():
        target=dest/name
        need(not target.exists(),'input collides with code '+name)
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(folder/name,target)
        need(sha(target)==h,'copy mismatch')
    for d in ('evidence','evaluation','results','logs','cache'):
        (dest/d).mkdir(exist_ok=True)
    print('staged',dest)
if __name__=='__main__':main()

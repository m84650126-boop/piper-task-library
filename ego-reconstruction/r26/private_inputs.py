"""Stage authorized files locally only. A portable private input pack must never go to git."""
from common import *
import xml.etree.ElementTree as ET
import shutil
def stage(plan,rig,prior,out):
    out.mkdir(parents=True,exist_ok=False)
    j=read(plan)
    for record in j['media']+[j['calibration']]:
        f=(plan.parent/record['file']).resolve()
        require(sha(f)==record['sha256'],'changed input')
        target=out/f.name
        require(not target.exists(),'duplicate input')
        shutil.copyfile(f,target)
        record['file']=f.name
    dump(out/'input.json',j)
    dump(out/'prior.json',dict(prior=read(prior)['prior']))
    tree=ET.parse(rig)
    (out/'assets').mkdir()
    for node in tree.findall('asset/mesh'):
        if not node.get('file'):continue
        f=(rig.parent/node.get('file')).resolve()
        target=out/'assets'/f.name
        if target.exists():require(sha(f)==sha(target),'colliding mesh path')
        else:shutil.copyfile(f,target)
        node.set('file','assets/'+f.name)
    tree.write(out/'rig.xml',encoding='utf-8')
    dump(out/'checksums.json',{f.relative_to(out).as_posix():sha(f)for f in out.rglob('*') if f.is_file()})
if __name__=='__main__':stage(*map(Path,sys.argv[1:]))

from boot import *
from agent import blender
from video import Run
import shutil
def render(out,index):
    root=out/'render';r=Run('all')
    c,m=load(out)
    d=mj.MjData(m);d.qpos[:]=c['q0'];mj.mj_forward(m,d)
    v=d.body('chassis')
    T=np.linalg.inv(c['world_from_vision'])@transform(v.xpos,v.xmat.reshape(3,3))
    require(d.qpos[-1]==0. and abs(d.qvel).max()==0,'initial condition')
    C=np.load(r.job['calibration']['file'])['C']
    views=[]
    for i in r.job['rounds'][index-1]:
        views.append(dict(**r.view(i,C[i]),local_rigid={'Free chassis':T}))
    dump(root/'job.json',dict(asset_sha256=sha(root/'final.blend'),scene=sha(out/'scene.json'),views=views,samples=5,source='forward kinematics q0'))
    blender('cycles_worker.py',root/'job.json')
    print('views ready',out,flush=True)
def reveal(out):
    require((out/'visual/reference.md').exists(),'freeze reference first')
    for i in range(1,4):shutil.copyfile(out/f'render/c{i}.png',out/f'visual/c{i}.png')
if __name__=='__main__':
    out=Path(sys.argv[1])
    render(out,int(sys.argv[2]))
    if (out/'visual/reference.md').exists():reveal(out)

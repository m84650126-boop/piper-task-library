from boot import *
from observe import Run,close_pose
from completion import geometry
from appearance import wood
from agent import blender
from surfaces import evidence
def build(folder):
    folder.mkdir(exist_ok=True)
    run=Run('all');C=np.load(run.job['calibration']['file'])['C']
    init=close_pose(run,C,rules['state_frame'])
    surf=evidence(run,C,init,folder)
    run.train=set(range(0,317,3))&run.train
    support=geometry(run,C,'hinge')
    wood(run,C,folder)
    dump(folder/'initial.json',dict(xy_yaw_angle=init,source=sha(Path('all/receipt.json')),camera=run.view(rules['state_frame'],C[rules['state_frame']]),closed_stop=True))
    dump(folder/'build.json',dict(profile='hinge',version=2,support=support,source=sha(folder/'initial.json'),board=surf))
    (folder/'render').mkdir(exist_ok=True)
    blender('generate_worker.py',folder/'build.json')
    print(init,support,surf)
if __name__=='__main__':build(Path('prototype'))

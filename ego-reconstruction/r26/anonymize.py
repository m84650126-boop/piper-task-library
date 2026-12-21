"""Separate evaluator exchange. Do not distribute the key to the reviewer."""
from common import *
import shutil
def make(root):
    data=root/'dynamics';folder=root/'blindexec';folder.mkdir(exist_ok=False)
    names=['idle','both','quarter','short','resist','left','decoupled','half']
    np.random.default_rng(6317).shuffle(names)
    key={}
    for i,n in enumerate(names):
        file=data/(n+'.npz')
        require(sha(file)==read(data/'run.json')['results'][n]['hash'],'trace drift')
        z=np.load(file)
        tag='ABCDEFGH'[i];key[tag]=n
        a=np.c_[np.arange(len(z['q']))*.02,z['q'],np.vstack([np.zeros((1,2)),z['touch']]),np.vstack([np.zeros((1,14)),z['cmd']]),np.vstack([np.zeros((1,3)),z['stats'][:,[0,2,3]]])]
        header=['t']+['q'+str(i)for i in range(16)]+['x','y','z','qw','qx','qy','qz','lid_rad','peak_L_N','peak_R_N']+['u'+str(i)for i in range(14)]+['peak_speed','peak_overlap_mm','peak_force_N']
        np.savetxt(folder/(tag+'.csv'),a,delimiter=',',fmt='%.12g',header=','.join(header),comments='')
    dump(root/'key.json',key)
    for i,k in enumerate(['view4','step000','step022','step029','step035','step042','step054','step072']):
        shutil.copyfile(root/'play'/(k+'.png'),folder/(str(i)+'.png'))
    shutil.copyfile(root/'raw/train/0_0.png',folder/'ref.png')
if __name__=='__main__':make(Path(sys.argv[1]))

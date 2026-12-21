"""A reproducible, calibrated stereo video fixture with no local dataset dependency."""
import sys,subprocess,json
from pathlib import Path
import cv2,numpy as np
from review import save,verify,need

def example(root):
    root=root.resolve();root.mkdir(exist_ok=False,parents=True)
    rng=np.random.default_rng(25)
    a=rng.integers(28,205,size=(192,400,1),dtype=np.uint8)
    img=np.repeat(a,3,axis=2)
    img[68:142,151:221,0]=12
    img[68:142,151:221,2]=25
    K=np.array([[210.,0,160],[0,210.,96],[0,0,1.]])
    C=np.repeat(np.eye(4)[None],50,axis=0)
    C[:,0,3]=np.arange(50)*.9/210
    np.savez(root/'poses.npz',C=C,K=K)
    rig=np.eye(4);rig[0,3]=-.06
    save(root/'rig.json',dict(right_from_left=rig.tolist(),right_K=K.tolist()))
    for name,off in [('left',0),('right',14)]:
        w=cv2.VideoWriter(str(root/(name+'.avi')),cv2.VideoWriter_fourcc(*'MJPG'),10,(320,192))
        need(w.isOpened(),'video encoder')
        for i in range(50):w.write(img[:,off+i:off+i+320].copy())
        w.release()
    subprocess.run([sys.executable,str(Path(__file__).with_name('from_video.py').resolve()),'left.avi','run','--right','right.avi',
        '--calibration','poses.npz','--stereo','rig.json','--K','210','210','160','96','--samples','2','--keyframes','8'],cwd=root,check=True)
    v=verify(root/'run/trial1')
    need(len(v['views'])==3,'render')
    print('Synthetic raw video check completed, no admission')
if __name__=='__main__':example(Path(sys.argv[1]))

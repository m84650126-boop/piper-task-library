"""Only frame zero of the stereo pair supplies geometry. Held views are copied for evaluation."""
from common import *
import cv2
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from video import Run,decode
from completion import geometry
from appearance import wood
from agent import blender

def fit(run,C):
    # Detect the two lower bezel corners and the exposed upper rim line.
    # The upright laptop class prior restricts the search. Never search a later frame.
    n=run.job
    T=np.array(n["right_from_left"])
    def project(s,side):
        x,y,rot,a=s
        X=np.array([[-.175,.111,.023],[.175,.111,.023],[0,.111-.235*np.cos(a),.023+.235*np.sin(a)]])
        v=(X@Rotation.from_euler("z",rot).as_matrix().T+[x,y,0]-C[:3,3])@C[:3,:3]
        if side:v=v@T[:3,:3].T+T[:3,3]
        return (v@np.array(n["right_K"] if side else run.K).T)[:,:2]/v[:,2:]
    observations=[]
    for side in [0,1]:
        g=cv2.cvtColor(run.frame(0,side),cv2.COLOR_BGR2GRAY)
        hints=project([0,0,0,np.pi/2],side)
        # corners sit above a light deck, edges of the dark glass are partly occluded by hands
        corners=[]
        _,labels=cv2.connectedComponents((g<46).astype('uint8'))
        cx,cy=hints[:2].mean(0).astype(int)
        bezel=labels[cy-36,cx]
        require(bezel>0,'no central glass')
        for i,(u,v) in enumerate(hints[:2].round().astype(int)):
            mask=labels[v-23:v+24,u-23:u+24]==bezel
            mask &= g[v-18:v+29,u-23:u+24]>78
            mask[35:]=False
            y,x=np.where(mask)
            require(len(x)>6,"no lower bezel")
            idx=np.argmax(y+(.6 if i else -.6)*x)
            corners.append([u-23+x[idx],v-23+y[idx]])
        u=int(np.mean(hints[:2,0]));v=int(hints[0,1])
        xs=np.arange(u-38,u+38)
        band=g[v-166:v-48,xs]
        dark=band<44
        good=dark.any(0)
        require(good.sum()>36,"occluded upper rim")
        ys=dark.argmax(0)+v-166
        observations.append((np.array(corners),np.polyfit(xs[good],ys[good],1)))
    def res(s):
        e=[]
        for i,(corners,line) in enumerate(observations):
            a,b,c=project(s,i)
            e.extend(np.r_[a-corners[0],b-corners[1],c[1]-np.polyval(line,c[0])])
        return np.array(e)
    result=least_squares(res,[0,0,0,1.7],bounds=([-.15,-.15,-.35,.8],[.15,.15,.35,2.3]),loss='soft_l1')
    std=np.linalg.pinv(result.jac.T@result.jac)*max(1,np.mean(result.fun**2))
    require(np.max(abs(result.fun))<16,'initial reprojection')
    return dict(xy_yaw_angle=result.x,bezel=observations,error_px=result.fun,local_sigma=np.sqrt(np.diag(std)),source="frame 0 stereo, calibrated rig and class dimensions")

def build(spec,root):
    root.mkdir(parents=True,exist_ok=False)
    decode(spec.resolve(),root/'raw')
    import shutil
    f=Path(read(spec)['calibration']['file'])
    if not f.is_absolute():shutil.copyfile(spec.parent/f,root/'raw'/'camera.npz')
    freeze(root)
def freeze(root):
    run=Run(root/'raw')
    require(0 in run.train and run.job['rounds'] and len(run.job['media'])==2,'stereo plan')
    cal=run.job['calibration'];f=Path(cal['file'])
    if not f.is_absolute():f=root/'raw'/'camera.npz'
    require(sha(f)==cal['sha256'],'camera digest')
    C=np.load(f)['C']
    run.train={0}
    initial=fit(run,C[0])
    initial['input_pair']=[sha(run.root/f'train/{s}_0.png') for s in range(2)]
    initial['camera']=run.view(0,C[0])
    print(initial,flush=True)
    dump(root/'initial.json',initial)
    support=geometry(run,C,'hinge')
    wood(run,C,root)
    dump(root/'build.json',dict(profile='hinge',version=2,support=support,source=sha(root/'initial.json')))
    (root/'render').mkdir(exist_ok=True)
    blender('generate_worker.py',root/'build.json')
    blender(str(HERE/'extract.py'),root/'build.json')
    # Only this separate file contains held camera transforms. It never enters dynamics.
    dump(root/'review_cameras.json',[run.view(i,C[i]) for i in run.job['rounds'][0]])
if __name__=='__main__':
    if len(sys.argv)==2:freeze(Path(sys.argv[1]))
    else:build(Path(sys.argv[1]),Path(sys.argv[2]))

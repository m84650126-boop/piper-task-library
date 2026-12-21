"""Small CPU regressions. No private file, renderer or network is needed."""
from common import *
import tempfile, unittest
from pathlib import Path
import lab, gates, review
from identify import synthetic
from initial import fit
from scipy.spatial.transform import Rotation
import cv2,mujoco as mj

class Tests(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(sha(UP/'policy.json'),read(HERE/'protocol.json')['policy'])
        p=read(UP/'policy.json')
        self.assertEqual(gates.physical({},p['physical'],'hinge')['status'],'BLOCK')
        self.assertEqual(gates.visual(dict(blind_review_pass=True),p['visual'])['status'],'BLOCK')
    def test_nonpassing(self):
        self.assertFalse(review.score(dict(rates=[1,.98,1,.70,1,1],views=[95]*3,sufficient=True,major=[]))['passed'])
    def test_calibration_is_not_ground_truth(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp);(f/'render').mkdir();(f/'render/final.blend').write_bytes(b'synthetic')
            dump(f/'params.json',dict(selected=dict(total_kg=1.75,lid_kg=.41,axis_I=.0077,drag_Nm=.51,damping_Nms=.095,pad_mu_k=.56)))
            synthetic(f,f,use_newton=False)
            for kind in ['slide','hinge']:
                a=read(f/f'synthetic/{kind}/result.json')
                self.assertFalse(a['scene_eligible'])
                np.testing.assert_allclose(list(a['fit'].values()),a['truth'],rtol=.002)
    def test_initial_stereo_only(self):
        K=np.array([[450.,0,480],[0,450,364],[0,0,1]])
        T=np.eye(4);T[0,3]=-.061
        C=np.eye(4);C[:3,:3]=Rotation.from_euler('x',-2.28).as_matrix()
        C[:3,3]=[0,-.14,.78]
        class Run:
            def frame(self,index,side):
                if index!=0:raise AssertionError('future data')
                a=np.full((728,960,3),168,np.uint8)
                y=.111-.235*np.cos(1.85);z=.023+.235*np.sin(1.85)
                X=np.array([[-.175,.111,.023],[.175,.111,.023],[.175,y,z],[-.175,y,z]])
                u=((X-C[:3,3])@C[:3,:3]+side*T[:3,3])@K.T
                cv2.fillConvexPoly(a,np.rint(u[:,:2]/u[:,2:]).astype('int32'),(10,10,10))
                return a
        run=Run();run.K=K;run.job=dict(right_from_left=T,right_K=K)
        self.assertLess(abs(fit(run,C)['xy_yaw_angle'][-1]-1.85),.07)
    def test_free_hinge(self):
        model=mj.MjModel.from_xml_string('<mujoco><worldbody><body><joint axis="1 0 0"/><geom type="box" size=".1 .1 .002" pos="0 .1 0" mass=".4"/></body></worldbody></mujoco>')
        d=mj.MjData(model);mj.mj_step(model,d,nstep=10)
        self.assertLess(d.qpos[0],0)
if __name__=='__main__':unittest.main()

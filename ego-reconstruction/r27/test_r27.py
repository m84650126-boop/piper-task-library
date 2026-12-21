"""No private assets or robot data required."""
import unittest
from boot import *
from inference import residual_rank,design,box_distance
from surfaces import plane,project
from audit27 import check_motion
from studio import features
from video import split
import gates,cv2
class Contract(unittest.TestCase):
    def test_shelf_plate(self):
        p=plane([0,0,2],[.5,0,0],[0,.25,0],200)
        self.assertEqual(p.shape,(100,200,3))
        self.assertTrue(np.allclose(project(p,np.eye(4),np.diag([400,400,1]))[0,0],[-50,25]))
    def test_repeated_raised_features(self):
        im=np.full((250,500,3),208,'uint8')
        for i in range(3):
            for j in range(7):
                cv2.rectangle(im,(10+j*60,10+i*50),(49+j*60,40+i*50),(21,21,21),-1)
        self.assertEqual(len(features(im)),21)
    def test_unmeasured_effort(self):
        t=np.linspace(0,5,500);q=.7+.5*np.sin(t);v=.5*np.cos(t)
        A=design(q,v,-.5*np.sin(t),.41,.009)
        self.assertEqual(residual_rank(A,np.ones(len(t),bool)),0)
        self.assertEqual(residual_rank(A,np.zeros(len(t),bool)),3)
        truth=np.array([.33,.08,.01])
        self.assertTrue(np.allclose(np.linalg.lstsq(A,A@truth,rcond=None)[0],truth))
    def test_non_contact(self):
        p=np.array([[[[0,-.2,.04],[0,-.2,0]]]])
        np.testing.assert_allclose(box_distance(p,np.zeros(1),.55,.36,.02),[[[.03,0]]])
    def test_release_window(self):
        a=dict(q=np.zeros((101,1)),stats=np.zeros((100,7)))
        a['q'][30]=1.5;a['stats'][15,:2]=1
        self.assertTrue(check_motion(a))
        a['q'][-17]=.1
        self.assertFalse(check_motion(a))
        a['q'][-17]=0;a['stats'][-1,1]=.01
        self.assertFalse(check_motion(a))
    def test_split(self):
        j=dict(rounds=rules['rounds'],train=[0,1],history=[])
        self.assertEqual(len(split(j)[1]),9)
        j['history']=[rules['rounds'][0][0]]
        with self.assertRaises(ValueError):split(j)
    def test_missing_cannot_pass(self):
        p=read(UP/'policy.json')
        self.assertEqual(sha(UP/'policy.json'),rules['policy_sha256'])
        self.assertEqual(gates.physical({},p['physical'],'hinge')['status'],'BLOCK')
        self.assertEqual(gates.visual(dict(blind_review_pass=True),p['visual'])['status'],'BLOCK')
if __name__=='__main__':unittest.main()

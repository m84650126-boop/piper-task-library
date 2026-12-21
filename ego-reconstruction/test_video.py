"""R25 offline geometry, data firewall and transfer checks."""
import json,unittest,tempfile
from pathlib import Path
import numpy as np,cv2
from from_video import schedule,media
from review import save,sha
from video import decode,Run,split
from factory import solve,unproject,initial
from raw import stereo
from tracks import pose
from completion import line_fit
from lab import compatibility

class VideoTest(unittest.TestCase):
    def test_schedule(self):
        train,r=schedule(150,[30,72,118],2)
        self.assertFalse(set(train+[30,72,118])&set(sum(r,[])))
        self.assertEqual(len(set(sum(r,[]))),6)
        with self.assertRaises(ValueError):split(dict(rounds=r+[r[1]],train=train,history=[]))
    def test_decode(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);mov=p/'clip.avi'
            wr=cv2.VideoWriter(str(mov),cv2.VideoWriter_fourcc(*'MJPG'),10,(160,120))
            for i in range(50):
                a=np.empty((120,160,3),'uint8');a[:]=[5*i,255-4*i,i]
                wr.write(a)
            wr.release()
            train,r=schedule(50)
            spec=dict(train=train,rounds=r,history=[],K=[125,125,80,60],size=[160,120],length=50,media=[media(mov)])
            save(p/'job.json',spec)
            decode(p/'job.json',p/'data')
            d=Run(p/'data');d.frame(train[0])
            with self.assertRaisesRegex(ValueError,'data split'):d.frame(r[0][0])
            (p/'data/train'/f'0_{train[0]}.png').write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'drift'):d.frame(train[0])
    def test_planar_pnp(self):
        K=np.array([[170.,0,228],[0,170,128],[0,0,1]])
        C=initial(K,[-.25,95,352,16,1],2)
        p=np.random.default_rng(25).uniform([10,30],[440,220],size=(150,2))
        X=unproject(K,C,p)
        T,v=solve(X,p,K,C)
        self.assertTrue(v['passed']);np.testing.assert_allclose(C,T,atol=1e-5)
        bad=p.copy();bad[2::3]+=28
        T2,v=solve(X,bad,K,C)
        self.assertFalse(v['passed']);np.testing.assert_allclose(T,T2,atol=1e-5)
    def test_metric_stereo(self):
        K=np.array([[210.,0,160],[0,210,96],[0,0,1.]])
        C=np.eye(4);D=np.eye(4);D[0,3]=.06
        a=np.random.default_rng(25).integers(0,255,(192,320,3),dtype='uint8')
        Z=stereo(a,np.roll(a,-14,axis=1),K,K,C,D)
        self.assertGreater((Z>0).mean(),.12)
        self.assertAlmostEqual(float(np.median(Z[Z>0])),.9,places=2)
    def test_end_motion(self):
        t={k:np.eye(4) for k in [6,7,8]}
        pose(t,9,'stack',1)
        t[8][0,3]=.4
        with self.assertRaisesRegex(ValueError,'moving'):pose(t,9,'stack',1)
    def test_support(self):
        x=np.linspace(-1,1,100)
        P=np.c_[x,x*.04+.61];P[:13,1]+=1
        v=line_fit(P,0,0)
        self.assertAlmostEqual(v[1],.61,places=5)
    def test_mismatched_trial(self):
        x=np.random.default_rng(25).normal(size=(40,4))
        rows=compatibility([(x,x@[1,2,3,4]),(x,x@[1,-2,3,4])])
        self.assertTrue(rows[0]['ok']);self.assertFalse(rows[1]['ok'])

if __name__=='__main__':unittest.main()

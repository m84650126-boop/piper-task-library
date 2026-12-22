import unittest,sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent/'code'))
from common import *
import numpy as np
from assess import validate,policy,fields
from lock import split
from hybrid import mix,visibility,frame_metrics
import gates
class TestCore(unittest.TestCase):
 def test_split(self):
  T=np.tile(np.eye(4),(200,1,1));T[:,0,3]=np.sin(np.arange(200)*.1)
  banned=[0,6,11,100,164,170,189];v,_=split(T,banned)
  for group in v:
   self.assertEqual(len(group),3)
   for i in group:self.assertGreater(min(abs(i-j)for j in banned),2);banned.append(i)
 def test_exhaustion(self):
  with self.assertRaises(ValueError):split(np.tile(np.eye(4),(31,1,1)),list(range(31)))
 def test_feedback(self):
  single={k:1 for k in fields};urgent=dict(single,blur=3)
  self.assertEqual(policy(2,[urgent,single]),policy(2,[single,urgent]))
  with self.assertRaises(ValueError):policy(2,[dict(single,xy=[1,2])])
  with self.assertRaises(ValueError):policy(2,[dict(single,structure=4)])
 def test_rubric(self):
  g=dict(scores=[90,85,85,85,85,85],views=[70,73,88,90],sufficient=True,major=0)
  self.assertTrue(validate(g)[1])
  for k in [dict(major=1),dict(sufficient=False),dict(scores=[89.9999,99,99,99,99,99]),dict(views=[69,90,90,90])]:
   self.assertFalse(validate(dict(g,**k))[1])
 def test_missing(self):
  p=read(P(__file__).parent/'code/policy.json');self.assertEqual(gates.physical({},p['physical'],'rigid')['status'],'BLOCK')
  self.assertEqual(gates.visual({},p['visual'])['status'],'BLOCK')
 def test_depth(self):
  v=np.zeros((32,32,3),np.uint16);v[:,:,1]=13000;v[:,:,2]=2048;v[3:10,:,0]=65535
  valid,z=visibility(v,1);im=np.zeros_like(v,dtype=np.uint8);known=np.ones_like(z)
  out,weight=mix(im,im+250,known,z,valid,z,dict(blend=.65,depth_factor=1))
  self.assertTrue(out[18,12].any());self.assertFalse(out[3:10].any())
  out,_=mix(im,im+250,known,z+.12,valid,z,dict(blend=.65,depth_factor=1));self.assertFalse(out.any())
 def test_metrics(self):
  a=np.random.default_rng(57).integers(0,250,(60,120,3),dtype=np.uint8)
  m=frame_metrics(a,a,np.ones(a.shape[:2],bool));self.assertEqual(m['mae'],0);self.assertAlmostEqual(m['ssim'],1,5);self.assertEqual(m['edge_f1'],1)
 def test_axes(self):
  a=dict(box=[0,0,1,1],depth=.5,axes='xz');v=grid(a,2,2);np.testing.assert_allclose(v[0,1],[.75,.5,.75])
  uv,z=project(v,np.eye(4),np.eye(3));np.testing.assert_allclose(uv[0,1],[1,2/3],rtol=1e-6)
if __name__=='__main__':unittest.main()

"""No private images or assets needed for these invariance and negative controls."""
import unittest,numpy as np
from common82 import split
from operators import support_mask,swept_clear
from fuse82 import complete,reduce,uvpoints
from collect import validate
from iterate import policy
class Transfer(unittest.TestCase):
 def test_split(self):
  for n in [181,404,711,95]:
   existing=[0,n//2,n-1]
   groups=split(n,existing);s=sum(groups,[])
   self.assertEqual(len(set(s)),9);self.assertTrue(all(abs(t-u)>2 for t in s for u in s+existing if t!=u))
   self.assertFalse(set(s)&set(existing))
  with self.assertRaises(ValueError):split(15,[0,6,12])
 def test_rename_and_translate(self):
  a={'axes':'xy','box':[-.15,-.15,.15,.15],'depth':0.}
  p=uvpoints(a,50,50)
  def trial(name,v):
   t=np.asarray(v,dtype='f')
   world=dict(bodies={name:dict(position=t,angle=.72)},contacts=[dict(body=name,position=[0,0,.018],angle=0,pitch=0,kind='box',size=[.11,.032,.036])])
   return support_mask(world,p+t)
  u=trial('obj1',[0,0,0])
  self.assertTrue(u.any());self.assertFalse(u.all())
  self.assertTrue(np.array_equal(u,trial('unseen',[3,-4,2])))
 def test_reject_moving_sample(self):
  v=np.full((25,33,3),71,dtype='uint8')
  t=np.ones(v.shape[:2],bool);t[3:5,6:9]=False
  d=reduce([(x,t,t) for x in [v,v,v+124]])
  self.assertEqual(int(d['counts'][0,0]),2);self.assertEqual(int(d['counts'][3,6]),0)
  self.assertEqual(int(d['source'][3,6]),-1)
  for method in ['harmonic','directional']:
   x=complete(~t,d['raw'],method)
   self.assertTrue((x[t]==v[t]).all());self.assertTrue(np.max(abs(x.astype(float)-71))<2)
 def test_no_feedback_addressing(self):
  x=dict(occlusion=3,structure=0,materials=1);y=dict(occlusion=0,structure=3,materials=2)
  a,b=policy(2,[x,y]),policy(2,[y,x]);a.pop('parent_review');b.pop('parent_review')
  self.assertEqual(a,b);self.assertNotEqual(a['micro'],policy(2,[x])['micro'])
  with self.assertRaises(ValueError):policy(2,[dict(x,target='group')])
 def test_swept_support(self):
  w=dict(bodies={'x':dict(position=[0,0,0],angle=np.pi/2)},contacts=[dict(kind='box',body='x',size=[.1,.02,.08],angle=0,pitch=0,position=[0,0,.04])])
  self.assertFalse(swept_clear(w,1,.07,.049,np.array([0,.07,0]),np.array([.8,.02,.42])))
  self.assertTrue(swept_clear(w,1,.07,.064,np.array([0,.07,0]),np.array([.8,.02,.42])))
 def test_rubric(self):
  g=dict(scores=[91]*6,views=[90]*4,major=0,sufficient=True)
  self.assertTrue(validate(g)[1])
  for e in [dict(major=1),dict(sufficient=False),dict(views=[69.99]+[100]*3),dict(scores=[89]+[100]*5),dict(scores=[99,74.9]+[100]*4)]:
   self.assertFalse(validate(dict(g,**e))[1])
if __name__=='__main__':unittest.main()

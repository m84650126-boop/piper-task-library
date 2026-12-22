import unittest
from feedback import check
from contact_repair import moves
class Tests(unittest.TestCase):
 def setUp(self):
  self.req=dict(parent='new',materials=['wall'],boxes={'trim':{'position':[0,0,0]}},surfaces=[])
 def test_patch(self):
  check(dict(parent='new',colors={'wall':'2233ee'},evidence='1 wall'),self.req)
 def test_reject(self):
  for change in [dict(parent='old'),dict(cameras=[]),dict(colors={'wall':'code'}),dict(lamps=float('nan')),dict(surface='unauthorized'),dict(struct=[dict(target='trim',size=[1,1,1],position=[0,1,0],**{'from':[0,0,0]})])]:
   with self.assertRaises(ValueError):check(dict(dict(parent='new',evidence='1 wall'),**change),self.req)
 def test_contact(self):
  s=dict(labels=['A'],tests={k:dict(drift_mm=[900]) for k in ['rest240','rest480']})
  def box(x,b):return dict(id='test',body=b,angle=0,pitch=0,kind='box',size=[.1,.1,.1],position=[x,0,.05])
  w=dict(bodies={'A':dict(position=[.09,0,0],angle=0)},contacts=[box(0,None),box(0,'A')])
  self.assertAlmostEqual(moves(w,s)[0]['displacement_mm'],10.3)
  w['bodies']['A']['position'][0]=.12
  self.assertFalse(moves(w,s))
if __name__=='__main__':unittest.main()

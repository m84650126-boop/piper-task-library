"""Check near-threshold counterexamples and sealed evidence independently."""
import unittest,copy
from coordinator import A,advance,score,read,require,sha,schedule
from gate import decide
class Locked(unittest.TestCase):
 def test_fresh(self):
  for k in ['blanket','shelf']:
   cfg=read(A/'evidence'/f'{k}_cal.json')
   seen=set(cfg['train']+cfg['reserved']+[9,cfg['N']-10])
   for pair in schedule(k):
    self.assertEqual(len(set(pair)),2)
    self.assertFalse(set(pair)&seen)
    seen.update(pair)
 def test_exact(self):
  for lab in ['实体','几何','支撑','材质','结构','跨视角','总分','视角','重大']:
   x=dict(major=0,views=dict.fromkeys(['1L','1R','2L','2R'],91.),dimensions=dict.fromkeys(['实体','几何','支撑','材质','结构','跨视角'],92.))
   x['pass']=True
   if lab=='视角':x['views']['2R']=69.999
   if lab=='重大':x['major']=1
   if lab=='总分':
    x['dimensions']=dict.fromkeys(x['dimensions'],83.)
    x['dimensions']['实体']=90
   if lab in x['dimensions']:x['dimensions'][lab]=89.999 if lab=='实体' else 74.999
   x['total']=sum(u*w for u,w in zip(x['dimensions'].values(),[.25,.20,.15,.10,.15,.15]))
   with self.assertRaises(ValueError):score(x)
 def test_decision(self):
  for i,v in enumerate([False,1,False,False,False]):
   args=[True,0,True,True,True];args[i]=v
   self.assertEqual(decide(*args),'hold')
 def test_no_more_rounds(self):
  v=advance(True)
  for r in v['rounds']:
   if r['passed']:self.assertNotIn(r['scene'],v['pending'])
  self.assertEqual(v['passed'],not v['pending'])
if __name__=='__main__':unittest.main()

import numpy as np
from scipy.spatial.transform import Rotation
def support_mask(world,points):
 occupied=np.zeros(points.shape[:2],bool)
 for name,b in world['bodies'].items():
  boxes=[s for s in world['contacts']if s['body']==name];bound=np.zeros(3)
  for s in boxes:
   half=np.array(s['size'])/2 if s['kind']=='box'else np.array([s['size'][0],s['size'][0],s['size'][1]/2])
   basis=abs(Rotation.from_euler('ZY',[s['angle'],s['pitch']]).as_matrix())
   bound=np.maximum(bound,abs(np.array(s['position']))+basis@half)
  local=(points-b['position'])@Rotation.from_euler('z',b['angle']).as_matrix()
  occupied|=np.all(abs(local)<bound+.005,axis=-1)
 return occupied

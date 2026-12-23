"""Measure rectified local material fields for geometry. No camera projection in the 3D scene."""
import numpy as np,cv2,json,hashlib,sys
from pathlib import Path
d=Path(__file__).resolve().parents[1]
out=d/'maps';out.mkdir(exist_ok=True)
src=[Path(p)for p in sys.argv[1:]]
if len(src)!=2:
 src=[d/'source1.jpg',d/'source2.jpg']
a,b=[cv2.imread(str(f))for f in src]
assert a.shape==b.shape==(6048,8064,3)
s=8064/3669
meta={}
def image(name,x,ext='jpg'):
 cv2.imwrite(str(out/(name+'.'+ext)),np.clip(x,0,255).astype('uint8'),[1,97] if ext=='jpg'else [])
def sample(name,arr,coords,w,h):
 m=cv2.getPerspectiveTransform(np.float32(coords)*s,np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]]))
 v=cv2.warpPerspective(arr,m,(w,h),flags=cv2.INTER_CUBIC)
 meta[name]={'view':1 if arr is a else 2,'quad':coords,'rgb':v.mean((0,1))[::-1].round(1).tolist()}
 return v
def surface(name,arr,quad,w,h,rgb,boost):
 v=sample(name,arr,quad,w,h).astype('f')
 # Separate spatial variation from illumination using a smooth envelope.
 smooth=cv2.resize(cv2.GaussianBlur(cv2.resize(v,(45,45)),(0,0),7),(w,h),interpolation=cv2.INTER_CUBIC)
 delta=np.log((v+10)/(smooth+10))
 delta=.32*delta+.68*cv2.cvtColor(delta,cv2.COLOR_BGR2GRAY)[:,:,None]
 v=np.array(rgb[::-1])*np.exp(np.clip(boost*delta,-.31,.31))
 image(name,v)
for n,(l,r)in enumerate([(562,845),(873,1155),(1178,1456),(1491,1766),(1800,2082),(2117,2390)]):
 surface('oak'+str(n),a,[[l,685],[r,685],[r-2,1195],[l,1195]],580,1050,[184,136,99],1.52)
surface('stone',b,[[365,2293],[3200,2280],[3652,2749],[17,2749]],3520,970,[162,160,162],1.12)
image('paper',sample('paper',a,[[1296,1625],[1394,1626],[1384,1673],[1291,1671]],230,108))
image('brand',sample('brand',a,[[2773,1534],[2851,1535],[2850,1563],[2771,1561]],176,64))
# Botanic UV field, (x,y) in quadrant of one petal from throat outwards
y,x=np.mgrid[0:1:384j,-1:1:384j];y=1-y
rng=np.random.default_rng(331)
for n in range(4):
 c=(np.exp(-2.3*x*x)*(.56+.44*np.maximum(0,np.sin(12*x+np.sin(6*y))))+.26)*np.exp(-1.75*y)
 veins=np.cos(42*x+8*y+5*x*y+np.sin(17*y+9*x))*np.exp(-2*y)
 spots=np.maximum(0,cv2.resize(rng.random((76,40)),(384,384),interpolation=2)-.79)
 al=np.clip(.23+c*.98+veins*.085+.14*np.sin(3*y-6*x+n*3)*np.exp(-y)+spots*.88,0,1)
 al*=np.clip((1-abs(x))*12+.06,.15,1)*np.clip((1-y)*11+.14,.15,1)
 c1=np.array([255,237,255]);c2=np.array([98,8,132]) if n!=2 else np.array([151,39,200])
 image('petal'+str(n),c1+(c2-c1)*al[:,:,None])
for n in range(2):
 prof=1-.31*np.abs(x)+.21*np.exp(-x*x*4200.)+.1*np.sin(47*(y-.21*np.abs(x)))**16
 leaf=np.array([31,77,30]if not n else [43,118,61])*prof[:,:,None]
 image('leaf'+str(n),leaf)
meta['inputs']=[hashlib.sha256(f.read_bytes()).hexdigest() for f in src]
(d/'surface_sources.json').write_text(json.dumps(meta,indent=2))


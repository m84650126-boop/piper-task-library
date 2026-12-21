from common import *
import sys
stage=sys.argv[1];stats={};rows=[]
for name in ['left_6','left_1036','right_6','right_1036']:
 s,n=name.split('_');i=int(n)
 a=cv2.resize(image(i,s),(1248,946),interpolation=cv2.INTER_AREA)
 b=cv2.imread(str(D/stage/(name+'.png')));assert b.shape==a.shape
 def red(im):
  B,G,R=cv2.split(im.astype('f'));return (R>1.65*G)&(R>1.5*B)&(R>53)
 x,y=red(a),red(b)
 stats[name]=dict(mae=float(cv2.absdiff(a,b).mean()),red_mae=float(cv2.absdiff(a,b)[x].mean()),red_iou=float((x&y).sum()/(x|y).sum()))
 rows.append(cv2.resize(np.hstack([a,b]),(1248,473),interpolation=cv2.INTER_AREA))
save(E/(stage+'_dev.json'),stats);jpg(E/(stage+'_dev.jpg'),np.vstack(rows[:2]));print(stats)

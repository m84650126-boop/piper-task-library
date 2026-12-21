from common import *
anc=read(E/'anchors.json')
begin=np.asarray(anc['0']['xyz']);end=np.asarray(anc['1043']['xyz'])
# Positive X along the joint between tiles, estimated slope from two shared wall joins.
X=begin[2]-end[10];X/=np.linalg.norm(X)
# Fit a level working plane from the bottle cap elevations and depth of the support.
X[2]=(np.mean(begin[9:11,2])-np.median(end[:10,2]))/(np.mean(begin[9:11,0])-np.median(end[:10,0]));X/=np.linalg.norm(X)
Z=np.array([-X[2],-.005,1.]);Y=np.cross(Z,X);Y/=np.linalg.norm(Y);Z=np.cross(X,Y);basis=np.stack([X,Y,Z],1)
o=end[10].copy();o[2]=np.median(end[:10,2])-.123
save(E/'axes.json',dict(basis=basis,origin=o,anchor='Observed wall tile intersection near end arrangement, projected to working surface. Inferred bottle height and level assumption, not bench metrology.'))
if __name__=='__main__':
 print('axes',o,basis)
 print('local wall points',local(begin[:10]),local(end))
 for i,xy,a,h in [(0,[[180,426],[554,310],[617,454],[310,572],[473,253],[1301,376],[685,693]],1,0),(0,[[1436,1230],[315,1007],[1301,376]],2,0),(1043,[[784,264],[887,707],[1334,678],[1450,725]],1,0)]:
  print(i,intersect(i,xy,a,h))
 print('start',intersect(0,read(P/'observe.json')['earlyCaps'],2,.123),intersect(110,[[1585,781],[1590,956]],2,.123))
 print('end',intersect(1043,read(P/'observe.json')['laterCaps'],2,.123))
 for p in read(P/'observe.json')['lyingBaseCap']:
  a,b=intersect(0,p,2,.034)
  print(a,b,np.linalg.norm(b-a))

from stereo import *
for k in ['books','toys']:
 d=A/'results'/k/'trial';q=read(d/'spec.json')
 tr=np.load(d/'end_traces.npz')['rest480']
 poses={n:tr[-1,j,:3] for j,n in enumerate(q['bodies'])} if k=='toys' else {}
 save(E/(k+'_settle.json'),poses)
 print(k,poses)

"""Compare independently re-rendered archives. Use held new views once, after selection only."""
from repair import *
import tarfile
from scipy.spatial.transform import Rotation
cv2.setNumThreads(3)
out=P('diagnostics');out.mkdir(exist_ok=True)
def jpg(name,a):
 dst=out/(name+'.jpg');dst.parent.mkdir(exist_ok=True,parents=True)
 cv2.imwrite(str(dst),cv2.resize(a,(864,655),interpolation=3),[1,92])
def compare(name,idx,files):
 rgb=[cv2.imread(str(f))for f in files]
 assert all(x.shape==(1456,1920,3)for x in rgb)
 for j,a in enumerate(rgb):jpg(f'{name}/{idx}_{j}',a)
 mae=lambda i,j:float(cv2.absdiff(rgb[i],rgb[j]).mean())
 info=dict(view=idx,sha=[sha(p) for p in files],mae=mae(0,1))
 if len(files)>2:info.update(archive_mae=mae(0,2),replay_delta=mae(1,2))
 return info
def historical(name,orig):
 r6=name=='bottles'
 root=P('r6'if r6 else 'r8');sub=P('results/sim'if r6 else 'results/'+name+'/release')
 new=read(root/sub/'spec.json');old=read(orig/sub/'spec.json');delta=[]
 for t,bodies in new['poses'].items():
  for k,b in bodies.items():
   other=old['poses'][t][k];trans=np.linalg.norm(np.subtract(b['xyz'],other['xyz']))*1000
   rot=Rotation.from_matrix(np.array(b['R']).T@other['R']).magnitude()*180/np.pi
   delta.append([float(trans),float(rot)])
 folder=root/'checks'/('release'if r6 else name);seal=read(folder/'binding.json')
 assert all(sha(root/sub/k)==v for k,v in seal.items())
 tests=read(root/sub/'tests.json');records=[];other=[];tt=[]
 for j,state in enumerate(['start','end']):
  for eye in ['left','right']:
   i=[5,1037][j] if r6 else [3,357 if name=='books'else 475][j]
   fn=f'{eye}_{i}.png'
   if r6:
    f=orig/'evaluation/release';assert sha(f/fn)==read(f/'hashes.json')[fn]
    files=[f/fn,folder/fn,f/('K_'+fn)]
    a=eye+'_'+str([2,1040][j])+'.png'
    other.append(compare('extra',a[:-4],[root/'cache/sealed'/a,root/'checks/bottles'/a]))
   else:
    k=state+'_1_'+eye
    assert np.allclose(new['views'][k]['T'],old['views'][k]['T'])and np.allclose(new['views'][k]['K'],old['views'][k]['K'])
    code=('M'if name=='books'else 'N')+str(j+1)+eye[0].upper()
    files=[root/'cache'/name/fn,folder/(k+'.png'),orig/'evaluation/anonymous'/(code+'.png')]
   records.append(compare(name,fn[:-4],files))
  r=tests['nominal'][state];tt.extend([r['rest']['max_mm']]if r6 else [r['rest240']['max_mm'],r['rest480']['max_mm']])
 return dict(views=records,extra=other,max_pose_delta_mm_deg=np.max(delta,axis=0).tolist(),nominal=tests['all_pass'],drift=max(tt),bodies=len(bodies),binding=seal,raw=sha(root/'input'/('source.mcap' if r6 else name+'.mcap')))
def fresh(k):
 root=P(k);s=read(root/'selection.json');d=root/path(s['active']);q=read(root/'registration.json')
 assert s['binding']['mesh']==sha(d/'scene.blend') and s['binding']['world']==sha(d/'world.json')==read(root/'state.json')['world']
 assert not set(q['train']) & set(q['reserved'])
 cal=read(root/'evidence'/(k+'_cal.json'));held=[];versions={}
 for v in ['v0','v1','v2']:
  p=root/path(v)
  if v!='v0':versions[v]=read(p/'decision.json')
  for i in read(p/'recipe.json')['views']:
   if v=='v0':jpg(k+'/ref_'+str(i),cv2.imread(str(root/'cache'/k/f'left_{i}.png')))
   jpg(k+'/'+v+'_'+str(i),cv2.imread(str(p/f'left_{i}.png')))
 for f in ['empty','lift']:jpg(k+'/'+f,cv2.imread(str(d/f'left_0_{f}.png')))
 for i in q['reserved'][:2]:
  for eye in ['left','right']:
   fn=eye+'_'+str(i)+'.png';ref=root/'evaluation/private'/fn
   assert sha(ref)==cal['hashes'][fn]
   held.append(compare(k,fn[:-4],[ref,d/fn]))
 for m in q['atlases']:
  h=cv2.imread(str(root/'evidence'/(m+'_coverage.png')),0);assert h is not None
  a=np.zeros((*h.shape,3),'uint8');a[:]=[70,76,97];a[h>0]=[48,176,238];a[h>75]=[136,158,33]
  cv2.imwrite(str(out/k/(m+'.png')),a)
 return dict(held=held,selection=s,plan=read(root/'plan.json'),physics=read(root/'state.json'),initial=read(root/'initial/state.json'),versions=versions,source=q['raw'],pairs=cal['N'],fit=q['coordinate_fit'],atlas=q['atlases'],train=q['train'],reserved=q['reserved'])
if __name__=='__main__':
 hist={k:historical(k,P(sys.argv[1 if k=='bottles' else 2])) for k in ['bottles','books','toys']}
 save(out/'summary.json',dict(replay=hist,novel={k:fresh(k) for k in ['cup','sponge']}))
 with tarfile.open('diagnostics.tgz','w:gz')as t:t.add(out)

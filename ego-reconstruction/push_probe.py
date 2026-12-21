"""Optional externally supplied MIT Push trial archive. Independent steady-motion cross-check, no transfer."""
from pathlib import Path
from review import save,sha,need
import numpy as np
import json,zipfile,sys

def run(file,out):
    digest=sha(file)
    need(digest=='c68b7a1739cf433cc385fe09bdf60f4a4d85b440eb1131e11ecf3c64713005a7','different MIT archive')
    rows=[]
    with zipfile.ZipFile(file) as data:
        for i in range(100):
            key=f'rect1_json/motion_surface=plywood_shape=rect1_a=0_v=20_i=0.000_s=0.500_t=0.000_rep={i:04}.json'
            record=json.loads(data.read(key))
            x=np.asarray(record['object_pose']);w=np.asarray(record['ft_wrench'])
            t=x[:,0]-x[0,0];s=w[:,0]-x[0,0]
            dist=np.linalg.norm(x[-1,1:3]-x[0,1:3])
            yaw=abs(np.unwrap(x[:,3])[-1]-np.unwrap(x[:,3])[0])
            pre=s<.12
            mask=(s>=.35)&(s<=.68)
            good=dist>=.006 and yaw<.04 and pre.sum()>8 and mask.sum()>=40
            value=None
            if good:
                bias=np.median(w[pre,1:3],axis=0)
                value=float(np.median(np.linalg.norm(w[mask,1:3]-bias,axis=1)))
            rows.append(dict(trial=i,split='fit'if i<80 else 'test',movement_m=float(dist),yaw_rad=float(yaw),force_N=value))
    def values(role):return np.asarray([r['force_N']for r in rows if r['split']==role and r['force_N']is not None])
    train,test=values('fit'),values('test')
    need(len(train)>=10 and len(test)>=3,'insufficient usable trials')
    estimate=float(np.median(train))
    yerr=float(np.sqrt(np.mean((test-estimate)**2))/np.sqrt(np.mean(train**2)))
    ref_mass=.8374
    res=dict(kind='benchmark',source=digest,subject='MIT Push rect1 / plywood / straight centre push',reference_mass_kg=ref_mass,
             fit_count=len(train),test_count=len(test),force_N=estimate,apparent_force_ratio=estimate/(ref_mass*9.81),
             test_force_nrmse=yerr,rows=rows,eligible=False,
             limits='Median wrench norm under nominal constant-speed centre pushes. No normal-force sensor, unknown force bias and transients. Not an identified Coulomb coefficient.')
    save(out,res)
    print(len(train),len(test),estimate,yerr)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

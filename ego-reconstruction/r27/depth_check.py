"""Check for a common depth bias against two stationary features. No correction is applied."""
from slide import *
def check(out):
    run=Run('all');K=run.K;C=np.load(run.job['calibration']['file'])['C']
    T=np.array(run.job['right_from_left']);K2=np.array(run.job['right_K'])
    p=read(out/'build.json')['support']['clamps']
    mid=(p[1]['xy'][0]+p[2]['xy'][0])*.5
    marks=dict(slot=[mid+.088,.194,.005],stop=[*p[2]['xy'],.024])
    src={r['frame']:r for r in read('translation.json')['rows']}
    result={}
    for name,pt in marks.items():
        values=[]
        for i in range(220,281,4):
            if i not in run.train:continue
            z,s=stereo_z(run.frame(i),run.frame(i,1),K,C[i],T,K2,project(np.array(pt),C[i],K))
            if s>.7:values.append([i,z,z-pt[2],src[i]['z_stereo']-.02675])
        if values:
            result[name]=dict(samples=values,reference_z=pt[2],median_residual_m=np.median(values,axis=0)[2:],warning='relative to reconstructed features, not a measured height')
    dump('depth_check.json',result)
    for k,v in result.items():print(k,len(v['samples']),v['median_residual_m'])
if __name__=='__main__':check(Path(sys.argv[1]))

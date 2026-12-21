"""Target instrument ingestion and separate analytic integration test. No video input."""
from common import *
import lab
def measured(root,calibration):
    asset=root/'render/final.blend'
    proposals={};subjects=set();n=0
    for model in ('slide','hinge'):
        file=calibration/model/'lab.json'
        spec=lab.validate(file);subjects.add(spec['subject'])
        require(spec['model']==model and spec['phase']=='horizontal' and spec['kind']=='controlled','wrong instrument')
        result=root/'calibrated'/model
        require(lab.calibrate(file,asset,result),'no controlled validation')
        proposals[model]=read(result/'proposal.json')
        n+=sum(t['split']=='test'for t in spec['trials'])
    require(len(subjects)==1,'subject changed')
    s,h=[proposals[m]['parameters']for m in ('slide','hinge')]
    lid=h['gravity_Nm']/(9.81*.1175)
    inertia=lid*(.235**2/3+.0075**2/12)
    require(0<lid<s['mass_kg'] and abs(h['inertia_kg_m2']/inertia-1)<.1,'reconcile mass distribution first')
    dump(root/'instrument.json',dict(proposals=proposals,test_count=n,warning='rigid uniform lid assumption, separate full-world test still required'))
    return dict(total_kg=s['mass_kg'],lid_kg=lid,drag_Nm=h['drag_Nm'],damping_Nms=h['damping_Nms_rad'],
                pad_mu_k=s['mu_k'],env_mu=s['mu_k'])

def synthetic(root,job,use_newton=True):
    # Separate calibrated load rig in software. These traces can never be admitted as hardware.
    p=read(root/'params.json')['selected']
    rig=job/'synthetic';rig.mkdir(parents=True,exist_ok=False)
    for model in ('hinge','slide'):
        folder=rig/model;folder.mkdir()
        h=model=='hinge'
        truth=[p['axis_I'],p['lid_kg']*9.81*.1175,p['drag_Nm'],p['damping_Nms']] if h else [p['total_kg'],p['pad_mu_k'],.32]
        rows=[]
        for j in range(6):
            t=np.linspace(0,1.25,1251);w=5+.23*j
            sign=(-1)**j
            v=sign*(.76+.29*np.sin(w*t+j)+.06*np.sin(11*t))
            a=sign*(.29*w*np.cos(w*t+j)+.66*np.cos(11*t))
            x=sign*(.76*t+.29*(np.cos(j)-np.cos(w*t+j))/w+.06*(1-np.cos(11*t))/11)
            if h:
                q=x+1.15-.55*sign
                f=truth[0]*a+truth[1]*np.cos(q)+truth[2]*sign+truth[3]*v
                mat=np.c_[t,q,v,f];header='time,position,velocity,torque'
            else:
                normal=p['total_kg']*9.81+.5*j+1.6*np.sin(4.4*t)
                f=truth[0]*a+truth[1]*sign*normal+truth[2]*v
                mat=np.c_[t,x,v,f,normal];header='time,position,velocity,force,normal'
            file=folder/f'trial{j}.csv'
            np.savetxt(file,mat,delimiter=',',header=header,comments='')
            rows.append(dict(id=file.stem,capture=file.stem,split='fit'if j<3 else 'test',file=file.name,sha256=sha(file)))
        spec=folder/'lab.json'
        dump(spec,dict(phase='horizontal',units='SI',kind='synthetic',subject='virtual instrument only',
             drive='motor_torque'if h else 'load_cell',free_of_hand_contact=True,model=model,trials=rows,asset_sha256=sha(root/'render/final.blend')))
        out=folder/'fit'
        fit=lab.fit(spec,out)
        a=lab.evaluate(spec,out,'scipy')
        b=lab.evaluate(spec,out,'newton') if use_newton else dict(eligible=False,agreement=None)
        require(not b['eligible'] and not a['eligible'],'synthetic leakage')
        dump(folder/'result.json',dict(truth=truth,fit=fit['parameters'],estimated_intervals=fit['interval95'],
             scipy=a['agreement'],newton=b['agreement'],equipment_samples=0,scene_eligible=False))
if __name__=='__main__':synthetic(Path(sys.argv[1]),Path(sys.argv[2]))

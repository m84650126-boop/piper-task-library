"""Analytic, measured-input fixture. Never qualifies a real asset."""
from pathlib import Path
import numpy as np
from review import save,sha
import lab

TRUTH=np.array([.72,.29,.38])
def create(root):
    root.mkdir(parents=True,exist_ok=False)
    m,mu,d=TRUTH
    rows=[]
    for k in range(6):
        t=np.linspace(0,1.6,801)
        s=(-1)**k
        w=4+.13*k
        v=s*(.55+.18*np.sin(w*t+k)+.06*np.sin(7*t))
        a=s*(.18*w*np.cos(w*t+k)+.42*np.cos(7*t))
        q=s*(.55*t+.18*(np.cos(k)-np.cos(w*t+k))/w+.06*(1-np.cos(7*t))/7)
        n=5.+k+np.sin(3*t)
        f=m*a+mu*n*s+d*v
        name=f'controlled_motion_{k}'
        p=root/(name+'.csv')
        np.savetxt(p,np.c_[t,q,v,f,n],delimiter=',',comments='',header='time,position,velocity,force,normal')
        rows.append(dict(id=name,capture=name,file=p.name,sha256=sha(p),split='fit' if k<3 else 'test'))
    fixture=root/'fixture.txt'
    fixture.write_text('Analytical slider, no physical asset.','utf8')
    job=root/'lab.json'
    save(job,dict(asset_sha256=sha(fixture),subject='Analytical slider',model='slide',units='SI',phase='horizontal',kind='synthetic',drive='load_cell',free_of_hand_contact=True,trials=rows))
    return job
def run(root,newton=False):
    file=create(root/'records')
    out=root/'output'
    fit=lab.fit(file,out)
    np.testing.assert_allclose(list(fit['parameters'].values()),TRUTH,rtol=.001)
    for backend in (['scipy','newton'] if newton else ['scipy']):
        verdict=lab.evaluate(file,out,backend)
        if not verdict['agreement'] or verdict['eligible']:raise RuntimeError('fixture failed or misclassified')
    print('Synthetic identification OK. Release prohibited.')

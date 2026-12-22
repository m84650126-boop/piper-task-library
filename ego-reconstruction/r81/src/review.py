"""Publish sealed render/reference pairs locally. Do not put this directory in git."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np

ROOT=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def save(p,x):
    with Path(p).open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,allow_nan=False,indent=2)
def need(ok,why):
    if not ok:raise ValueError(why)
def rigid(T):
    a=np.array(T,float)
    need(a.shape==(4,4) and np.isfinite(a).all() and np.allclose(a[3],[0,0,0,1]) and np.allclose(a[:3,:3].T@a[:3,:3],np.eye(3),atol=1e-5) and abs(np.linalg.det(a[:3,:3])-1)<1e-5,'nonrigid transform')
def validate(root):
    p=root/'render';j=read(p/'job.json')
    need(sha(p/'final.blend')==j['asset_sha256'],'asset binding')
    ids=[a['frame']for a in j['views']]
    need(len(ids)==len(set(ids)) and len(ids)>=3 and j['train'] and all(type(i)==int and i>=0 for i in ids+j['train']),'split')
    need(not set(ids).intersection(j['train']+j['prior_reviews']),'reused view')
    need(1<=j['samples']<=4096,'sampling')
    names=set(j['views'][0].get('local_rigid',{}))
    for a in j['views']:
        rigid(a['c2w'])
        need(len(a['size'])==2 and all(16<=x<=8192 for x in a['size']) and len(a['K'])==4 and np.isfinite(a['K']).all() and min(a['K'][:2])>0,'intrinsics')
        need((not names or a.get('pose_sources')) and set(a.get('local_rigid',{}))==names and set(a.get('pose_sources',[]))<=set(j['train']),'motion source')
        for t in a.get('local_rigid',{}).values():rigid(t)
    return j
def verify(root):
    import cv2
    p=root/'render';j=validate(root);r=read(p/'trace.json');refs=read(root/'refs/refs.json')
    need(r['asset']==j['asset_sha256'] and r['input']==sha(p/'job.json') and r['code']==sha(ROOT/'cycles_worker.py') and not r['compositor'] and not r['sequencer'] and r['backend']=='CYCLES CPU' and r['geometry_objects']>0,'not a direct render')
    seen=set();result=[]
    for n,(a,b,c) in enumerate(zip(j['views'],r['views'],refs['views'],strict=True),1):
        need(a['frame']==b['frame']==c['frame'] and b['max_projection_error_px']<.05,'camera drift')
        ref=root/'refs'/f'r{n}.png';im=p/f'c{n}.png'
        need(sha(im)==b['png'] and sha(ref)==c['sha256'],'image drift')
        x,y=[cv2.imread(str(z))for z in [ref,im]]
        need(x is not None and y is not None and x.shape==y.shape and list(x.shape[1::-1])==a['size'],'image dimensions')
        key=hashlib.sha256(x.tobytes()).hexdigest()
        need(key not in seen,'duplicate reference');seen.add(key)
        result.append(dict(frame=a['frame'],full_mae=float(cv2.absdiff(x,y).mean()),reference=sha(ref),candidate=sha(im)))
    return dict(asset=r['asset'],camera=r['input'],trace=sha(p/'trace.json'),views=result)
def packet(cases,dest):
    need(1<=len(cases)<=24,'case count')
    dest.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(ROOT/'rubric.md',dest/'rubric.md')
    manifest={}
    for i,root in enumerate(cases):
        alias=chr(88-i);manifest[alias]=verify(root)
        for n in range(1,len(manifest[alias]['views'])+1):
            shutil.copyfile(root/'refs'/f'r{n}.png',dest/f'{alias}_r{n}.png')
            shutil.copyfile(root/'render'/f'c{n}.png',dest/f'{alias}_c{n}.png')
    save(dest.parent/(dest.name+'.binding.json'),manifest)
def inspect_packet(cases,dest):
    binding=read(dest.parent/(dest.name+'.binding.json'))
    need(len(cases)==len(binding) and sha(ROOT/'rubric.md')==sha(dest/'rubric.md'),'rubric or count')
    for i,root in enumerate(cases):
        alias=chr(88-i);x=verify(root)
        need(binding[alias]==x,'different revision')
        for n,row in enumerate(x['views'],1):
            for tag,key in [('c','candidate'),('r','reference')]:
                need(sha(dest/f'{alias}_{tag}{n}.png')==row[key],'packet changed')
    return binding
def score(row):
    ratings=row['rates'];views=row['views']
    need(len(ratings)==6 and len(views)>=3 and all(0<=q<=1 for q in ratings) and all(q is None or 0<=q<=100 for q in views),'invalid score')
    total=float(np.dot(ratings,[25,20,15,10,15,15]))
    good=row['sufficient'] is True and not row['major'] and total>=85 and ratings[0]>=.9 and min(ratings[1:])>=.75 and all(q is not None and q>=70 for q in views)
    return dict(total=total,passed=good)
if __name__=='__main__':
    import sys
    packet([Path(x)for x in sys.argv[2:]],Path(sys.argv[1]))

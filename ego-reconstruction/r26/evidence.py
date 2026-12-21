"""Optional independent evidence. Missing data stays unknown. Never use simulated responses as observations."""
from common import *
import lab, gates
def supplement(root,scene,visual,physical,rows):
    folder=root/'evidence'
    links={}
    for name in ['geometry','world']:
        spec=folder/(name+'.json')
        if not spec.exists():continue
        r=read(spec)
        require(r['scene']==scene and r['reviewer'].strip() and r['trace']==sha(root/'dynamics/both.npz'),'external binding')
        gates.check_hashes(folder,r['files'])
        links[name]=sha(spec)
        if name=='geometry':
            import cv2
            def mask(f):
                require(f in r['files'],'unregistered mask')
                a=cv2.imread(str(lab.local(folder,f)),0)
                require(a is not None and a.shape==x.shape[:2]and a.max()>0,'mask')
                return a>0
            for i,(box,item) in enumerate(zip(visual['frames'],r['views'],strict=True),1):
                L=root/f'blind/r{i}.png';R=root/f'blind/c{i}.png'
                require(box['frame']==item['frame'] and sha(L)==item['reference'] and sha(R)==item['candidate'],'wrong view')
                x=cv2.imread(str(L));y=cv2.imread(str(R))
                box['background_mae']=float(cv2.absdiff(x,y)[mask(item['background'])].mean())
                values=[]
                for a,b in item['full_masks']:
                    left,right=mask(a),mask(b)
                    values.append(float((left&right).sum()/(left|right).sum()))
                require(values,'no asset masks');box['full_mask_iou']=min(values)
            visual.update(coverage=r['coverage'],appearance_pass=r['appearance_pass'])
        else:
            # Only external known-input cal records and a new independent response can qualify.
            require(read(root/'params.json')['calibration']==sha(root/'instrument.json'),'missing calibration')
            require(r['origin']=='independent_hardware' and r['unit']=='rad' and r['response'] in r['files'],'unknown source')
            cal=read(root/'instrument.json')
            require(all(cal['proposals'][k]['asset']==sha(root/'render/final.blend') for k in ['hinge','slide']),'calibration binding')
            require(r['capture'] and r['time_synced'] is True and r['raw_record'] in r['files'],'missing hardware log')
            table=np.loadtxt(lab.local(folder,r['response']),delimiter=',',skiprows=1,ndmin=2)
            idx=table[:,0].astype(int)
            require(table.shape[1]==2 and np.array_equal(idx,table[:,0]) and np.all(np.diff(idx)>0) and idx[0]>0 and idx[-1]<len(rows['q']),'bad timestamps')
            require(np.isfinite(table).all() and not np.array_equal(rows['q'][idx,-1],table[:,1]),'invalid response or copied simulation')
            physical.update(independent_response=r['independent_response'],observed=table[:,1].tolist(),
                simulated=rows['q'][idx,-1].tolist(),normalization_si=r['normalization_si'],observable='hinge angle',unit='rad',
                contacts_verified=r['contacts_verified'],parameter_evidence=r['parameter_evidence'])
    return links

from boot import *
import secrets,shutil
def package(out):
    sims=out/'sim';folder=out/'motion'
    cases=['active','idle','decoupled','half']
    secrets.SystemRandom().shuffle(cases)
    key={}
    folder.mkdir(exist_ok=False)
    for i,k in enumerate(cases):
        f=sims/f'{k}.npz'
        if sha(f)!=read(sims/f'{k}.json')['trace']:raise ValueError('trace changed')
        z=np.load(f);q=z['q']
        header='t,angle_deg,base_x,base_y,base_z,L_N,R_N,speed,overlap_mm,force_N,'+','.join('u%d'%i for i in range(14))
        data=np.c_[np.arange(len(q))*DT,np.rad2deg(q[:,-1]),q[:,16:19],np.vstack([np.zeros((1,5)),z['stats'][:,:5]]),np.vstack([np.zeros((1,14)),z['cmd']])]
        name=chr(65+i)
        np.savetxt(folder/(name+'.csv'),data,fmt='%.11g',delimiter=',',header=header,comments='')
        key[name]=k
    for j in range(6):shutil.copy(out/f'play/motion{j}.png',folder/f'm{j}.png')
    dump(out/'key.json',key)
    dump(out/'motion_binding.json',{f.name:sha(f) for f in folder.iterdir()})
if __name__=='__main__':package(Path(sys.argv[1]))

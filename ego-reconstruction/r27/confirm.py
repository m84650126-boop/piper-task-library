"""Reintegrate every saved robot command and compare all recorded states."""
from boot import *
from simulate import replay
def confirm(folder):
    c,m=load(folder)
    tr=folder/'sim/active.npz';a=read(folder/'sim/active.json')
    require(a['trace']==sha(tr) and a['scene']==sha(folder/'scene.json'),'drift')
    z=np.load(tr);require(np.array_equal(z['q'][0],c['q0']),'start mismatch')
    err=replay(m,z)
    result=dict(max_abs_error=err,trace=sha(tr),scene=a['scene'],rows=len(z['cmd']))
    dump(folder/'replay.json',result)
    print(folder,result,flush=True)
    require(err<1e-8,'replay divergence')
if __name__=='__main__':
    for path in sys.argv[1:]:confirm(Path(path))

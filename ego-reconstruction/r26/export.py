"""Export only validated solver states, plus mesh buffers for the same rig."""
from assemble import *
def export(root):
    root=root.resolve()
    dynamics=root/'dynamics'
    c,m=load(root);r=read(dynamics/'run.json')
    require(r['scene']==sha(root/'scene.json'),'scene drift')
    tr=dynamics/'both.npz';require(sha(tr)==r['results']['both']['hash'],'trace drift')
    z=np.load(tr);q=z['q']
    require(r['results']['both']['replay']<1e-8 and np.array_equal(q[0],c['q0']),'unverified controls')
    d=mj.MjData(m)
    P=np.linalg.inv(c['world_from_vision'])
    rig=[];meshes={}
    for i in range(m.ngeom):
        if m.geom_group[i] not in (1,2) or m.geom_type[i]!=mj.mjtGeom.mjGEOM_MESH:continue
        k=int(m.geom_dataid[i])
        if str(k) not in meshes:
            a=m.mesh_vertadr[k];b=m.mesh_faceadr[k]
            meshes[str(k)]=[m.mesh_vert[a:a+m.mesh_vertnum[k]],m.mesh_face[b:b+m.mesh_facenum[k]]]
        rig.append(dict(id=i,mesh=str(k),body=m.body(m.geom_bodyid[i]).name,color=m.geom_rgba[i]))
    require(len(rig)>=22,"rig visuals missing")
    out=root/'play';out.mkdir(exist_ok=True)
    buf={}
    for k,(v,f) in meshes.items():buf['v'+k]=v;buf['f'+k]=f
    np.savez_compressed(out/'robot.npz',**buf)
    poses=[]
    for i in sorted(set(range(0,len(q),5))|{len(q)-1}):
        d.qpos[:]=q[i];mj.mj_forward(m,d)
        def matrix(b):return P@transform(b.xpos,b.xmat.reshape(3,3))
        poses.append(dict(index=i,angle=q[i,-1],base=matrix(d.body('chassis')),lid=matrix(d.body('display')),robot=[matrix(d.geom(g['id']))for g in rig]))
    dump(out/'states.json',dict(scene=r['scene'],trace=sha(tr),visual=sha(root/'render/final.blend'),buffers=sha(out/'robot.npz'),robot=rig,poses=poses))
    dump(out/'job.json',dict(state_hash=sha(out/'states.json'),review=read(root/'review_cameras.json'),initial=read(root/'initial.json')['camera']))
    from agent import blender
    blender(str(HERE/'render.py'),out/'job.json')
if __name__=='__main__':export(Path(sys.argv[1]))

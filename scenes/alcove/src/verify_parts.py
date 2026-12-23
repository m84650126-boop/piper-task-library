"""Compile each component with its shared resources. Compare inertias, geometry and freedom of motion."""
from pathlib import Path
import json, mujoco as mj, numpy as np
from export_parts import read_glb
D=Path(__file__).resolve().parents[1]

def main():
    index=json.loads((D/'assets/inventory.json').read_text())
    original=mj.MjModel.from_xml_path(str(D/'simulation.xml'))
    n_free=n_hinge=0
    for name,meta in index.items():
        glb,blob=read_glb(D/'assets'/meta['glb'])
        assert glb['nodes'][0]['name']==name and not glb['nodes'][0].get('translation')
        assert all(v.get('byteOffset',0)+v['byteLength']<=len(blob) for v in glb['bufferViews'])
        m=mj.MjModel.from_xml_path(str(D/'assets'/meta['mjcf']))
        src=original.body(name)
        node=m.body(name)
        assert m.nbody==2 and m.njnt==1
        assert m.ngeom==int(src.geomnum[0]) and sum(m.mesh_facenum)==meta['triangles']
        assert np.allclose(node.mass,src.mass) and np.allclose(node.inertia,src.inertia)
        for i in range(m.ngeom):
            a,b=m.geom(i),original.geom(m.geom(i).name)
            for field in ('pos','quat','size','contype','conaffinity','friction'):
                assert np.allclose(getattr(a,field),getattr(b,field),atol=1e-7),(name,i,field)
        d=mj.MjData(m)
        if meta['kind']=='free':
            n_free+=1
            assert m.nv==6 and m.nu==0
            d.xfrc_applied[node.id,0]=meta['mass_prior_kg']
            for _ in range(20):mj.mj_step(m,d)
            assert d.qpos[0]>0 and d.qpos[2]<0
        else:
            n_hinge+=1
            assert m.nv==1 and m.nu==1
            d.ctrl[0]=.55
            for _ in range(480):mj.mj_step(m,d)
            assert .50<d.qpos[0]<.61
        assert np.isfinite(d.qpos).all()
    assert n_free==8 and n_hinge==24
    print('Validated',n_free,'free bodies and',n_hinge,'hinged doors')
if __name__=='__main__':main()


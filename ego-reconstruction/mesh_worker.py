"""Pack a fused surface in a Blender scene. Runs inside Blender."""
import bpy, json, hashlib, sys
from pathlib import Path
import numpy as np
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
root=Path(sys.argv[-1]).resolve()
build=json.loads((root/'build.json').read_text('utf8'))
if sha(root/'mesh.npz')!=build['mesh']:raise ValueError('mesh changed')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
world=scene.world=bpy.data.worlds.new('Neutral')
world.use_nodes=True
bg=world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(1.,1.,1.,1.)
mat=bpy.data.materials.new('Measured RGB proxy')
mat.use_nodes=True
tree=mat.node_tree
node=tree.nodes.new('ShaderNodeVertexColor');node.layer_name='RGB'
tree.links.new(node.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
with np.load(root/'mesh.npz',allow_pickle=False) as d:
    xyz,rgb,faces,labels=[d[k] for k in ('xyz','rgb','faces','labels')]
for label in np.unique(labels):
    face=faces[labels[faces[:,0]]==label]
    ids,reindex=np.unique(face,return_inverse=True)
    mesh=bpy.data.meshes.new('Surface')
    mesh.from_pydata(xyz[ids].tolist(),[],reindex.reshape(-1,3).tolist())
    mesh.update();mesh.materials.append(mat)
    col=mesh.color_attributes.new(name='RGB',type='FLOAT_COLOR',domain='POINT')
    c=rgb[ids]/255.
    col.data.foreach_set('color',np.c_[np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4),np.ones(len(c))].astype('f').ravel())
    obj=bpy.data.objects.new(f'label_{label}',mesh)
    scene.collection.objects.link(obj)
    if label>0:
        carrier=bpy.data.objects.new(f'instance_{label}',None)
        scene.collection.objects.link(carrier)
        obj.parent=carrier
        obj['r25_contact_status']='unverified measured surface'
        carrier['r25_role']='movable geometry'
        carrier['r25_local_bounds']=[float(x)for x in np.ptp(xyz[ids],axis=0)]
folder=root/'render';folder.mkdir(exist_ok=False)
asset=folder/'final.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(asset))
job={k:build[k] for k in ['views','train','prior_reviews','samples']}
job['asset_sha256']=sha(asset)
job['build_sha256']=sha(root/'build.json')
(folder/'job.json').write_text(json.dumps(job,indent=2),'utf8')

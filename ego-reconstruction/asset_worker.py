"""Edit a copy of a packed rig. No images from the evaluation folder are loaded."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
path=Path(sys.argv[-1]).resolve()
job=json.loads(path.read_text('utf8'));v=job['version']
bpy.ops.wm.open_mainfile(filepath=job['seed'],use_scripts=False)
scene=bpy.context.scene;objects=scene.objects
if job['profile']=='hinge':
    axis=objects['Hinge axis']
    for obj in objects:
        if obj.name.split('.')[0]=='Knuckle':
            if obj.parent!=axis:raise ValueError('unexpected hinge parent')
            obj.location.y=obj.location.z=0.
            obj['r25_joint']='coaxial'
    axis['r25_motion']='revolute local X'
    axis['r25_anchor']=[0.,.111,.023]
    for obj in objects:
        if obj.name.split('.')[0]=='Knuckle':
            bpy.context.view_layer.update()
            if (axis.matrix_world.inverted()@obj.matrix_world.translation).yz.length>1e-5:raise ValueError('joint misalignment')
    scene.view_settings.exposure=-2.04 if v==1 else -2.15
    for name in ('Worktop','Adjacent worktop'):
        mat=objects[name].active_material
        for n in mat.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED' and not n.inputs['Roughness'].is_linked:n.inputs['Roughness'].default_value=.52
else:
    ob=objects['Microfibre']
    ob['r25_motion']='shell / rest state'
    scene.view_settings.exposure=-1.38
    scene['r25_fold_width']=.32
    # Keep both folded and stationary layers in the same world pose.
    for o in objects:
        if o.name.startswith('Layer '):o['r25_contact']='fabric/fabric'
if v>=2 and job['profile']=='hinge':
    texture=bpy.data.images.load(str(path.parent/'wood.png'));texture.pack()
    for name in ('Worktop','Adjacent worktop'):
        o=objects[name]
        for p in o.data.vertices:
            if (o.matrix_world@p.co).y<-.32:p.co.y-=.049/o.scale.y
        o.data.update()
        tree=o.active_material.node_tree
        uv=tree.nodes.new('ShaderNodeUVMap');uv.uv_map='R23'
        tx=tree.nodes.new('ShaderNodeTexImage');tx.image=texture
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        tree.links.new(uv.outputs[0],tx.inputs[0]);tree.links.new(tx.outputs[0],bs.inputs['Base Color'])
    for o in objects:
        if o.name.startswith(('Cable bezel','Cable recess','Insert','Floating cover')):o.scale.x*=1.055
        if o.name.startswith(('Clamp core','Clamp shell','Clamp bevel','Cable bezel','Cable recess')) and o.active_material:
            o.active_material=o.active_material.copy()
            bs=next((n for n in o.active_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if bs:
                bs.inputs['Metallic'].default_value=.55
                bs.inputs['Base Color'].default_value=(.18,.17,.155,1) if o.name.startswith('Clamp')else (.39,.42,.44,1)
    bpy.ops.mesh.primitive_cube_add(location=(0,0,-.765))
    o=bpy.context.object;o.name='Floor | inferred plane';o.dimensions=(6,6,.03)
    mat=bpy.data.materials.new('Warm floor / estimated');mat.use_nodes=True
    bs=next(t for t in mat.node_tree.nodes if t.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.16,.054,.024,1);bs.inputs['Roughness'].default_value=.35
    o.data.materials.append(mat)
if v>=2 and job['profile']=='stack':
    for name in ('Upper shelf','Soffit lip'):
        o=objects[name]
        # Shorten only the projecting end, keep the opposite cabinet wall anchored.
        hi=max(p.co.x for p in o.data.vertices)
        for p in o.data.vertices:
            if p.co.x>hi-.02/o.scale.x:p.co.x-=.129/o.scale.x
        o.data.update()
    paper=objects['Curved kraft backdrop']
    for p in paper.data.vertices:
        if p.co.z>.05:p.co.y*=.994
    paper.data.update()
    scene.view_settings.exposure=-1.31
scene['r25_version']=v;scene['r25_status']='UNVERIFIED CONTACT'
scene['r25_source']=job['source']
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path.parent/'render/final.blend'),compress=True)

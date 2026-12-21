"""Map a scene's semantic roles to the generic surface and illumination modules."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from materials import surface,assign,array_features,planar
from illumination import setup
path=Path(sys.argv[-1]);p=json.loads(path.read_text('utf8'))
root=path.parent;src=root.parent/'prototype'
bpy.ops.wm.open_mainfile(filepath=str(src/'render/final.blend'),use_scripts=False)
sc=bpy.context.scene;obs=sc.objects
setup(p['lights'])
for layer in p['layers']:
    if layer.get('image'):layer['image']=src/layer['image']
    mat=surface(layer)
    objects=[o for o in obs if o.name.split('.')[0]==layer['target']]
    if 'array' in layer:
        array_features(objects[0],layer['array'],layer['dimensions'],layer['centre'],mat)
        for o in objects:bpy.data.objects.remove(o,do_unlink=True)
    else:
        for o in objects:
            if layer.get('image'):planar(o,*layer['dimensions'])
            assign(o,mat,layer.get('face'))
for o in list(obs):
    if o.name.startswith('badge inset'):bpy.data.objects.remove(o,do_unlink=True)
for name,spec in p['shape'].items():
    o=obs.get(name)
    if not o:continue
    for k,v in spec.items():
        if k=='xyz':o.location=v
        if k=='width':o.scale.x*=v/o.dimensions.x
# Preserve the exact local bind transform for later solver FK.
sc['surface_recipe']=p['id']
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'render/final.blend'),compress=True)

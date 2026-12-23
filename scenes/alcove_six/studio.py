"""Run with Blender 5.1 and the original alcove/counter.blend."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.device='CPU';s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.08
s.render.use_persistent_data=True
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='8'
s.render.use_file_extension=True
bpy.context.preferences.filepaths.save_version=0
# Give embedded textures portable names before saving.
if hasattr(bpy.data,'use_autopack'):bpy.data.use_autopack=False

for im in bpy.data.images:
    if im.source=='FILE'and not im.packed_file:
        im.filepath=str(D.parent/'alcove'/'maps'/Path(im.filepath).name)
        im.pack()
    if im.packed_file:
        name=im.name
        im.filepath_raw='//maps/'+name
        for f in im.packed_files:
            if not f.is_property_readonly('filepath'):f.filepath=im.filepath_raw
for im in bpy.data.images:
    if im.packed_file:assert im.size[0]
def add_camera(name,eye,at,lens):
    obj=bpy.data.objects.new(name,bpy.data.cameras.new(name))
    s.collection.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(Vector(at)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    obj.data.lens=lens
    obj.data.clip_start=.001
    obj.data.sensor_fit='HORIZONTAL'
    return obj
if not bpy.data.objects.get('SixOnCounter'):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(D/'six.glb'),import_pack_images=True,merge_vertices=False)
    imported=set(bpy.data.objects)-before
    roots=[o for o in imported if o.parent is None]
    print('IMPORTED',len(imported),[o.name for o in roots],flush=True)
    assert len(roots)==6
    collection=bpy.data.collections.new('09 | Handled objects')
    s.collection.children.link(collection)
    for obj in imported:
        for c in list(obj.users_collection):c.objects.unlink(obj)
        collection.objects.link(obj)
    bpy.context.view_layer.update()
    z=json.loads((D/'placement.json').read_text('utf8'))['worktop_z']
    for ob in roots:
        meshes=[x for x in ob.children_recursive if x.type=='MESH']
        points=[x.matrix_world@v.co for x in meshes for v in x.data.vertices]
        print('LIMITS',ob.name,[(round(min(p[i]for p in points),6),round(max(p[i]for p in points),6))for i in range(3)],'bottom mm',round(1000*(min(p[2]for p in points)-z),3),flush=True)
    add_camera('SixOnCounter',(.062,-.588,1.56),(-.019,.181,.99),31.5)
    add_camera('ThreadDetail',(.434,.045,1.052),(.392,.149,.98),40)
    add_camera('HandTools',(.015,-.245,1.395),(.029,.186,.994),34)
    add_camera('GallerySix',(.41,-2.36,1.62),(0,.29,1.265),25)
    s.camera=bpy.data.objects['SixOnCounter']
    s.render.resolution_x=1800;s.render.resolution_y=1080
    s.render.filepath='//table.png'
    s.cycles.samples=32
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=bpy.data.objects['Mug']
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'counter.blend'),compress=True,relative_remap=False)
def render(cam,label,w,h,samples):
    s.camera=bpy.data.objects[cam];s.render.resolution_x=w;s.render.resolution_y=h;s.cycles.samples=samples
    s.render.filepath=str(D/(label+'.png'));bpy.ops.render.render(write_still=True)
    print('DONE',label,flush=True)
if '--' in sys.argv:
    mode=sys.argv[sys.argv.index('--')+1]
    if mode=='tools':
        obj=bpy.data.objects['HandTools']
        obj.location=(.015,-.245,1.395)
        obj.rotation_euler=(Vector((.029,.186,.994))-obj.location).to_track_quat('-Z','Y').to_euler()
        obj.data.lens=34
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'counter.blend'),compress=True,relative_remap=False)
        render('HandTools','tools',1150,690,10)
    if mode=='hardware':
        bpy.data.objects['ThreadDetail'].data.lens=40
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'counter.blend'),compress=True,relative_remap=False)
        render('ThreadDetail','hardware',1120,672,12)
    if mode in ('hero','all'):render('SixOnCounter','table',1660,996,13)
    if mode in ('details','all'):
        render('ThreadDetail','hardware',1120,672,12)
        render('HandTools','tools',1150,690,10)
        render('Photo_2','wide',1400,1050,9)


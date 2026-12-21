"""Blender-only entry. Takes packed geometry, camera and optional rigid states. Never reads references."""
from pathlib import Path
import hashlib,json,os,sys,math
import bpy
from mathutils import Matrix,Vector

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,message):
    if not ok: raise ValueError(message)
def main(job):
    j=json.loads(job.read_text('utf8'))
    root=job.parent
    path=root/'final.blend'
    require(digest(path)==j['asset_sha256'],'asset drift')
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
    sc=bpy.context.scene
    require(not any(library for library in bpy.data.libraries),'pack linked libraries')
    require(not any(i.source in ('MOVIE','SEQUENCE') or (i.source in ('FILE','TILED') and not i.packed_file) for i in bpy.data.images if i.type not in ('RENDER_RESULT','COMPOSITING')),'pack all still textures, remove footage')
    require(not any(x.type=='MESH' and x.data.shape_keys and x.data.shape_keys.animation_data for x in sc.objects),'use a frozen snapshot')
    sc.render.use_compositing=False
    sc.render.use_sequencer=False
    sc.render.use_border=False
    sc.render.use_multiview=False
    sc.render.film_transparent=False
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=j['samples']
    sc.cycles.seed=2401
    sc.render.threads_mode='FIXED'
    sc.render.threads=int(os.environ.get('EGO_THREADS','6'))
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.resolution_percentage=100
    # A fresh camera prevents inherited constraints, shifts or image plates.
    data=bpy.data.cameras.new('calibration')
    cam=bpy.data.objects.new('holdout',data)
    sc.collection.objects.link(cam)
    sc.camera=cam
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36.
    data.clip_start=.005
    data.clip_end=500.
    data.dof.use_dof=False
    audit=[]
    for i,v in enumerate(j['views']):
        W,H=v['size']
        fx,fy,cx,cy=v['K']
        sc.render.resolution_x=W
        sc.render.resolution_y=H
        ar=fx/fy
        sc.render.pixel_aspect_x=max(1,1/ar)
        sc.render.pixel_aspect_y=max(1,ar)
        data.lens=36*fx/W
        data.shift_x=(W*.5-cx)/W
        data.shift_y=(cy-H*.5)*ar/W
        cam.matrix_world=Matrix(v['c2w'])@Matrix.Diagonal((1.,-1.,-1.,1.))
        for name,transform in v.get('local_rigid',{}).items():
            obj=sc.objects.get(name)
            require(obj is not None and obj.type=='EMPTY' and not obj.constraints and not obj.animation_data,'uncontrolled transform '+name)
            obj.matrix_basis=Matrix(transform)
        bpy.context.view_layer.update()
        # project three known camera-space rays with the actual Blender projection
        from bpy_extras.object_utils import world_to_camera_view
        error=[]
        for x,y in [(W*.5,H*.5),(.2*W,.1*H),(.75*W,.85*H)]:
            world=Matrix(v['c2w'])@Vector(((x-cx)/fx,(y-cy)/fy,1.))
            p=world_to_camera_view(sc,cam,world)
            error.append(math.hypot(p.x*W-x,(1-p.y)*H-y))
        require(max(error)<.05,'camera projection error '+str(error))
        file=root/f'c{i+1}.png'
        require(not file.exists(),'use a fresh render folder')
        bpy.ops.render.render(write_still=False)
        bpy.data.images['Render Result'].save_render(str(file),scene=sc)
        audit.append(dict(frame=v['frame'],png=digest(file),max_projection_error_px=max(error),bytes=file.stat().st_size))
    require(digest(path)==j['asset_sha256'],'asset changed while rendering')
    info=dict(asset=digest(path),input=digest(job),code=digest(Path(__file__)),blender=bpy.app.version_string,backend='CYCLES CPU',compositor=False,sequencer=False,geometry_objects=sum(o.type=='MESH'and not o.hide_render for o in sc.objects),views=audit)
    (root/'trace.json').write_text(json.dumps(info,indent=2),'utf8')
if __name__=='__main__':main(Path(sys.argv[-1]).resolve())

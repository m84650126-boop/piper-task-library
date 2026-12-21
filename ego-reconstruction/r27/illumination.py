"""Separate scene-lighting module. Bounded diffuse level and rectilinear area lights."""
import bpy
from mathutils import Vector
def setup(config):
    sc=bpy.context.scene
    for o in list(sc.objects):
        if o.type=='LIGHT':bpy.data.objects.remove(o,do_unlink=True)
    sc.view_settings.exposure=config['exposure']
    sc.world.color=tuple(config['ambient'])
    for source in config['emitters']:
        light=bpy.data.lights.new(source['id'],'AREA')
        light.energy=source['power'];light.color=source['rgb'];light.shape='DISK';light.size=source['diameter']
        o=bpy.data.objects.new(source['id'],light);sc.collection.objects.link(o)
        o.location=source['position'];o.rotation_euler=(Vector(config['focus'])-o.location).to_track_quat('-Z','Y').to_euler()

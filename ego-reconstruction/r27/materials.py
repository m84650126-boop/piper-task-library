"""Asset-agnostic PBR layers, planar observations and repeated raised features."""
import bpy,math
from mathutils import Vector
def surface(spec):
    m=bpy.data.materials.new(spec['id']);m.use_nodes=True;t=m.node_tree
    bs=next(v for v in t.nodes if v.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*spec['color'],1.)
    for field,key in [('Roughness','roughness'),('Metallic','metallic'),('Coat Weight','coat'),('Coat Roughness','coat_roughness'),('IOR','ior')]:
        if key in spec:bs.inputs[field].default_value=spec[key]
    if spec.get('image'):
        im=t.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(spec['image']));im.image.pack();im.extension='EXTEND'
        t.links.new(im.outputs['Color'],bs.inputs['Base Color'])
    if spec.get('micro'):
        noise=t.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=spec.get('frequency',320)
        noise.inputs['Detail'].default_value=3
        bump=t.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00015;bump.inputs['Strength'].default_value=spec['micro']
        t.links.new(noise.outputs['Fac'],bump.inputs['Height']);t.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m
def planar(o,width,height,origin=(0,0),local=True):
    uv=o.data.uv_layers.new()
    for i,l in enumerate(o.data.loops):
        v=o.data.vertices[l.vertex_index].co
        if not local:v=o.matrix_local@v
        uv.data[i].uv=((v.x-origin[0])/width+.5,(v.y-origin[1])/height+.5)
def assign(obj,mat,face=None):
    index=len(obj.data.materials);obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        if face is None or poly.normal.z*face>.9:poly.material_index=index
def array_features(template,boxes,dimensions,centre,material):
    w,h=dimensions
    generated=[]
    for i,(u,v,du,dv) in enumerate(boxes):
        obj=template.copy();obj.data=template.data.copy()
        bpy.context.scene.collection.objects.link(obj)
        obj.name=template.name.split('.')[0]+' relief '+str(i)
        obj.location=(centre[0]+(u-.5)*w,centre[1]+(.5-v)*h,centre[2])
        scale=[w*du/obj.dimensions.x,h*dv/obj.dimensions.y]
        for p in obj.data.vertices:p.co.x*=scale[0];p.co.y*=scale[1]
        obj.data.update()
        bpy.context.view_layer.update()
        planar(obj,w,h,centre[:2],False);assign(obj,material)
        generated.append(obj)
    return generated

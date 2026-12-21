"""Build a rail-local workcell. All geometry is free of source photographs."""
import bpy,json,sys,math
from mathutils import Matrix
from pathlib import Path
cfg=Path(sys.argv[-1]).resolve()
j=json.loads(cfg.read_text('utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='NONE'
sc['r25_scale']='relative units only'
def mat(key,color,rough=.4,metal=0):
    m=bpy.data.materials.new(key);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return m
belts=[mat('laminate',(.003,.086,.098),.31),mat('belt',(.004,.156,.075),.58)]
steel=mat('brushed guide',(.63,.61,.53),.49,.48)
edge=mat('rail edge',(.24,.26,.27),.55,.52)
dots=mat('ink',(.008,.017,.076))
card=mat('paper',(.95,.94,.99),.6)
base=mat('carrier',(.88,.71,.44))
amber=mat('mark',(.91,.41,.023))
def box(name,at,size,m,fillet=0,parent=None):
    x,y,z=[s/2 for s in size]
    vs=[(x*a,y*b,z*c)for c in [-1,1] for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[[3,2,1,0],[4,5,6,7]]+[[i,(i+1)%4,(i+1)%4+4,i+4] for i in range(4)]
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],f);me.update()
    o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
    o.parent=parent;o.location=at
    me.materials.append(m)
    if fillet:
        b=o.modifiers.new('edge radius','BEVEL');b.width=fillet;b.segments=3
    return o
box('support bed',(-1,-1.54,-.05),(7,3,.1),belts[0],.003)
box('conveyor',(-1,1.54,-.05),(7,3,.1),belts[1],.003)
box('guide',(-1,0,-.014),(7,.10,.048),steel,.003)
box('upper lip',(-1,.046,.01),(7,.007,.007),edge,.001)
box('lower lip',(-1,-.045,.01),(7,.008,.009),edge,.001)
for n in range(-140,81):
    box('index',(n*.031,-.051,.009),(.011,.012,.005),steel)
for i in range(-8,6):
    box('mount',(i*.46,0,.011),(.006,.094,.002),edge)
    for yy in [-.028,.028]:
        box('fastener',(i*.46+.018,yy,.012),(.011,.011,.003),edge,.001)
box('post',(0,0,.65),(.129,.092,1.28),steel,.005)
box('post seam',(-.045,-.047,.65),(.007,.002,1.28),edge)
if j['version']>=2:
    for u in range(-13,5):
        for offset in [-.32,-.54]:
            x=u*.255
            box('recess',(x,offset,.0003),(.021,.021,.001),edge,.0003)
            box('socket',(x,offset,.001),(.012,.012,.001),dots)
    # Material slots stay attached to the fixture, including temporary occlusion.
    for m in belts:
        nodes=m.node_tree.nodes
        bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=136
        bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.14;bump.inputs['Distance'].default_value=.002
        m.node_tree.links.new(noise.outputs[0],bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs[0],bs.inputs['Normal'])
for k,n in j['counts'].items():
    l,w=j['dims'][k]
    for i in range(n):
        name=k+str(i)
        root=bpy.data.objects.new(name,None);sc.collection.objects.link(root)
        root.matrix_basis=Matrix(j['initial'][name]);root['r25_motion']='free';root['r25_bound']=[l,w,.012]
        if k=='piece':
            box('blank',(0,0,0),(l,w,.012),base,.004,root)
            box('printing',(-.31*l,0,.0065),(.23*l,w*.79,.001),amber,.0003,root)
            for x,y in [(-.36,.18),(-.32,-.18),(.22,.0)]:
                box('mark',(x*l,y*w,.0075),(.018,.016,.001),dots,0,root)
        else:
            box('backing',(0,0,-.004),(l,w,.004),card,.001,root)
            for u in range(22):
                for v in range(4):box('cell',((u-10.5)*l/22,(v-1.5)*w/4,-.001),(.016,.023,.002),dots,0,root)
sc.world=bpy.data.worlds.new('ambient');sc.world.color=(.46,.51,.54)
bpy.ops.object.light_add(type='AREA',location=(-1.8,-.1,2.5))
light=bpy.context.object;light.data.shape='RECTANGLE';light.data.size=5;light.data.size_y=.18;light.data.energy=134
sc.view_settings.view_transform='Standard'
sc.view_settings.exposure=-.55 if j['version']==1 else -.28
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(cfg.parent/'render/final.blend'),compress=True)

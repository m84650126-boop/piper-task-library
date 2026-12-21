"""Seed-free category completion. Packed meshes in metres. No evaluation imagery."""
import bpy,sys,math,json
from mathutils import Matrix
from pathlib import Path
from math import sin,cos,pi
cfg=Path(sys.argv[-1]).resolve()
job=json.loads(cfg.read_text('utf8'));geo=job['support']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene['units']='metres, calibrated camera coordinate frame'
scene['release']='research hypothesis'
def mat(name,rgb,rough=.55,metal=0,bump=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tr=m.node_tree;bs=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    if bump:
        tex=tr.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=340;tex.inputs['Detail'].default_value=3
        n=tr.nodes.new('ShaderNodeBump');n.inputs['Strength'].default_value=.26;n.inputs['Distance'].default_value=bump
        tr.links.new(tex.outputs[0],n.inputs['Height']);tr.links.new(n.outputs[0],bs.inputs['Normal'])
        if 'Sheen Weight' in bs.inputs:bs.inputs['Sheen Weight'].default_value=.17
    return m
def spawn(n,m,p,xyz,r=(0,0,0)):
    o=bpy.data.objects.new(n,m);scene.collection.objects.link(o);o.parent=p;o.location=xyz;o.rotation_euler=r
    return o
def mesh(n,v,f,m,p=None,xyz=(0,0,0),r=(0,0,0),b=.0):
    d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update();d.materials.append(m)
    o=spawn(n,d,p,xyz,r)
    if b:
        q=o.modifiers.new('physical edge','BEVEL');q.width=b;q.segments=4
    return o
def box(n,at,dim,m,b=0,p=None,r=(0,0,0)):
    x,y,z=[a*.5 for a in dim]
    v=[(i*x,j*y,k*z)for k in [-1,1]for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[[3,2,1,0],[4,5,6,7]]+[[i,(i+1)%4,(i+1)%4+4,i+4]for i in range(4)]
    return mesh(n,v,f,m,p,at,r,b)
def tube(name,at,radius,h,m,p=None,rot=(0,0,0),span=0):
    v=[]
    for t in [-1,1]:
        for i in range(48):
            ang=pi*2*i/48
            v.append((cos(ang)*radius+(span if cos(ang)>0 else -span),sin(ang)*radius,t*h/2))
    f=[list(range(48))[::-1],list(range(48,96))]+[(i,(i+1)%48,(i+1)%48+48,i+48)for i in range(48)]
    return mesh(name,v,f,m,p,at,rot,min(.0007,h*.24))
def light(at,energy,size,rgb):
    o=spawn('Area',bpy.data.lights.new('soft','AREA'),None,at)
    o.data.energy=energy;o.data.size=size;o.data.color=rgb
def fabric(n,m,p,w,h,z,amplitude,phase,N=55):
    points=[];faces=[]
    for i in range(N+1):
        for j in range(N+1):
            x=j/N-.5;y=i/N-.5
            A=amplitude
            bend=A*(.54*sin(18*x+2*y+phase)+.28*sin(33*y+phase+3*x)+.18*sin(66*x*y+2*phase))
            edge=max(abs(x),abs(y))
            dz=A*(.35*sin(97*y+phase)+.32*sin(83*x+phase))*max(0,(edge-.43)/.07)
            points.append((w*x+.65*A*sin(19*y+phase),h*y+.77*A*sin(16*x+phase),z+bend+dz))
            k=i*(N+1)+j
            if i*j:faces.append([k-N-2,k-N-1,k,k-1])
    o=mesh(n,points,faces,m,p)
    for f in o.data.polygons:f.use_smooth=True
    sub=o.modifiers.new('continuous weave','SUBSURF');sub.render_levels=1
    solid=o.modifiers.new('fold thickness','SOLIDIFY');solid.thickness=.006 if w<.5 else .002
    if w<.5:
        bevel=o.modifiers.new('hem','BEVEL');bevel.width=.0014;bevel.segments=3
    return o
room=spawn('support frame',None,None,(*geo['anchor'],0),(0,0,geo['yaw']))
black=mat('rubber',(.012,.014,.021),.54)
al=mat('alloy',(.4,.43,.48),.27,.64)
cream=mat('paint',(.47,.43,.36),.6,0,.0004)
scene.world=bpy.data.worlds.new('ambient')
scene.world.color=(.27,.29,.32)
if job['profile']=='hinge':
    wall=mat('plaster',(.35,.40,.46),.8,0,.0008)
    box('wall',(-1,.015,.02),(3,.03,2.4),wall,.001,room)
    box('wall return',(.015,-1,.02),(.03,2.05,2.4),wall,.001,room)
    box('polished floor',(-1,-1,-.747),(3.6,3,.022),mat('red wood',(.16,.046,.032),.26),.001,room)
    wood=mat('measured detail',(.37,.23,.12),.54)
    tr=wood.node_tree
    tex=tr.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(cfg.parent/'wood.png'));tex.image.pack();tex.extension='EXTEND'
    bs=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
    tr.links.new(tex.outputs[0],bs.inputs['Base Color'])
    for x in [-.624,-1.876]:
        top=box('worktop',(x,-.605,-.017),(1.249,1.21,.034),wood,.002,room)
        bpy.context.view_layer.update()
        uv=top.data.uv_layers.new()
        for j,l in enumerate(top.data.loops):
            u=top.matrix_world@top.data.vertices[l.vertex_index].co
            uv.data[j].uv=((u.x+1.76)/2.416,1-(.812-u.y)/1.18)
    box('roller shade',(-.98,-.024,.655),(1.35,.024,.72),black,.003,room)
    box('weighted rail',(-.98,-.04,.296),(1.36,.028,.017),al,.003,room)
    for x in [-1.29,-1.18,-.866]:
        box('fixture',(x,-.012,.168),(.043,.015,.052),mat('hook',(.12,.135,.078),.44),.004,room)
        box('hook',(x,-.027,.14),(.004,.024,.032),al,.001,room,(.56,0,0))
    for mark in geo['clamps']:
        x,y=mark['xy']
        tube('wire stop',(x,y,.006),.026,.012,black)
        tube('ring',(x,y,.014),.023,.012,al)
        tube('cap',(x,y,.021),.0195,.003,black)
    mid=sum(m['xy'][0] for m in geo['clamps'][-2:])/2
    for z,r,span,matl in [(.001,.034,.076,al),(.003,.031,.074,black),(.005,.026,.063,al)]:
        tube('cable slot',(mid,.194,z),r,.0018,matl,span=span)
    parent=spawn('Free chassis',None,None,(0,0,0));parent['type']='movable body'
    hinge=spawn('Hinge axis',None,parent,(0,.111,.023));hinge['axis']=[1.,0.,0.];hinge['type']='revolute'
    stop=hinge.constraints.new('LIMIT_ROTATION')
    stop.owner_space='LOCAL';stop.use_limit_x=True;stop.min_x=-2.55;stop.max_x=0
    stop.use_limit_y=True;stop.use_limit_z=True
    box('unibody',(0,-.006,.009),(.351,.24,.015),al,.004,parent)
    for row in range(5):
        for col in range(14):
            box('key',((col-6.5)*.022,.083-row*.021,.0178),(.019,.018,.003),black,.001,parent)
    box('touchpad',(0,-.077,.0168),(.128,.066,.0006),cream,.0002,parent)
    tube('hinge',(0,0,0),.006,.26,al,hinge,(0,pi/2,0))
    box('lid',(0,-.1175,0),(.35,.235,.0075),mat('satin shell',(.62,.69,.79),.27,.13),.003,hinge)
    box('display',(0,-.1175,-.004),(.337,.218,.001),black,.0003,hinge)
    shell=mat('graphite',(.03,.044,.06),.29)
    for i in range(5):box('badge inset',((i-2)*.009,-.117,.00385),(.006,.008,.00018),shell,0,hinge,(0,0,.35))
    light((-.55,.15,1.69),72,1.62,(.97,.98,1.))
    scene.view_settings.exposure=-1.25
else:
    canvas=mat('support cloth',(.54,.395,.15),.8,0,.002)
    box('support',(-.76,-.59,-.034),(1.56,1.19,.055),cream,.003,room)
    fabric('cover',canvas,spawn('cover reference',None,room,(-.76,-.59,0)),1.54,1.18,.001,.003,0,88)
    box('cabinet side',(.016,-.735,.41),(.032,1.49,1.15),cream,.004,room)
    box('side rim',(-.003,-.56,.4),(.019,.036,1.2),cream,.004,room)
    box('shelf',(-.76,-.14,.553),(1.5,.28,.042),cream,.002,room)
    kraft=mat('kraft',(.26,.10,.051),.75,0,.0005)
    box('backboard',(-.77,.04,.4),(1.58,.055,1.1),kraft,.006,room)
    paper=fabric('flexible lining',kraft,spawn('roller',None,room,(-.77,-.021,.311),(pi/2-.035,0,0)),1.54,.622,0,.004,3,80)
    lower=spawn('Towels / stationary lower layers',None,None,(.417,0,0))
    layer=spawn('pile origin',None,lower,(-.417,0,0))
    top=spawn('Top towel / XPBD',None,None,(0,0,0))
    for i,color in enumerate([(.94,.49,.028),(.15,.42,.51),(.66,.034,.078),(.64,.72,.041),(.72,.80,.048)]):
        m=mat('terry',color,.82,0,.0017)
        p=layer if i<4 else top
        leaf=spawn('fold rest',None,p,(.005*sin(i*4),.006*cos(i),0),(0,0,.025*sin(i)))
        o=fabric('panel',m,leaf,.32-.002*i,.325-.003*i,.009+.008*i,.0034,i,68)
        o['simulation']='elastic rest mesh, uncalibrated'
        if i in (1,4):box('sewn tag',(.081,-.166,.009+.008*i),(.024,.035,.001),cream,.0004,leaf)
    light((-.44,-.48,1.28),46,1.35,(1.,.79,.55))
    scene.view_settings.exposure=-1.25
if job['version']>=2:
    if job['profile']=='hinge':
        scene.view_settings.exposure=-1.60
        for o in list(scene.objects):
            if o.name.startswith(('roller shade','weighted rail')):o.location.z-=.048
            if o.name.startswith('fixture') and o.location.x>-.95:
                o.scale.x=.43;o.scale.z=.45
                o.data.materials[0]=cream
        # Route a free hanging return loop beside the shade. Its back side is unobserved.
        curve=bpy.data.curves.new('cord centreline','CURVE')
        curve.dimensions='3D';curve.bevel_depth=.0019;curve.bevel_resolution=3
        spine=curve.splines.new('POLY')
        pts=[(-.32,-.045,.68),(-.32,-.045,.241)]
        pts.extend([(-.256-.064*cos(pi*i/24),-.045,.241-.064*sin(pi*i/24)) for i in range(25)])
        pts.append((-.192,-.045,.68))
        spine.points.add(len(pts)-1)
        for q,t in zip(spine.points,pts):q.co=(*t,1)
        curve.materials.append(mat('polyester',(.42,.43,.43)))
        spawn('blind cord',curve,room,(0,0,0))
        for mark in geo['clamps']:
            x,y=mark['xy']
            box('stop tab',(x,y-.021,.011),(.022,.018,.012),black,.003)
            tube('rim',(x,y,.0225),.022,.002,al)
            tube('insert',(x,y,.024),.018,.002,black)
        tube('recess trim',(mid,.194,.006),.024,.002,mat('brushed insert',(.53,.55,.57),.42,.31),span=.063)
    else:
        box('junction',(-.009,-.035,.278),(.032,.014,.56),mat('wall reveal',(.109,.097,.073),.84),.002,room)
        # Long cover crease in table coordinates and a rolled return on the kraft sheet.
        deck=scene.objects['cover']
        for v in deck.data.vertices:
            x,y,z=v.co
            ridge=y-.344+.023*sin(6*x)+.08*x
            v.co.z+=.008*math.exp(-((ridge/.014)**2))-.0038*math.exp(-(((ridge+.024)/.017)**2))
            v.co.z+=.004*sin(137*y-17*x)*math.exp(-((x+.255)/.14)**2)
        deck.data.update()
        for v in paper.data.vertices:
            x,y,z=v.co
            v.co.z+=.006*sin(23*x+y*7)+.021*math.exp(-((y+.284)/.036)**2)*math.exp(-((x+.17)/.12)**2)
        paper.data.update()
        for o in list(scene.objects):
            if o.name.startswith('panel'):
                idx=int(o.name[-3:]) if '.' in o.name else 0
                if idx==1:o.scale.y=1.12
                if idx==2:o.scale.x=1.03
                if idx==4:o.scale.y=.97
            if o.name=='shelf':o.location.x-=.042
        scene.view_settings.exposure=-1.22
scene['r25_source']=job['source']
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(cfg.parent/'render/final.blend'),compress=True)

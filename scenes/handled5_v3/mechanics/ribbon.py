"""A discrete bending rod with rectangular contact sections, compliant in both principal axes."""
from .discover import *
import mujoco as mj
def find(root,tag,name):return next(v for v in root.iter(tag) if v.get('name')==name)
def build(source,rec,law,length,dst=None,fixed_root=False,sliding=False,step=None):
    if not 0<length<=rec['stroke']+1e-9:raise ValueError("extension outside the given stroke")
    x=E.parse(source).getroot();world=x.find('worldbody')
    tip=find(x,'body',rec['exit_body']);b=next(p for p in x.iter('body') if tip in p)
    feed=find(x,'joint',rec['feed']);drum=find(x,'joint',rec['drum'])
    if not np.allclose(nums(feed,'axis'),[1,0,0]):raise ValueError('require a local X feed axis')
    drum_body=next(o for o in b if drum in o)
    tip.remove(feed)
    orig=nums(tip,'pos')
    # Infer the broad dimension from the flattest solid of the end effector.
    plates=[nums(g,'size')*2 for g in tip.findall('geom') if g.get('type')=='box']
    w=max(plates,key=lambda a:a[1]/a[2])[1] if plates else law['width_m']
    t=law['collision_thickness_m'];rho=law['linear_density_kg_m']
    n=max(law['min_links'],min(law['max_links'],math.ceil(length/law['spacing_m'])))
    h=length/n if not sliding else step
    if sliding:n=math.floor(length/h+1e-8)
    if fixed_root:
        for f in b.findall('freejoint'):b.remove(f)
    for skin in x.findall('./deformable/skin'):
        if any(bone.get('body')==rec['exit_body'] for bone in skin.findall('bone')):x.find('deformable').remove(skin)
    b.remove(tip)
    inert=drum_body.find('inertial');mass=float(inert.get('mass'))
    if rho*length>=mass:raise ValueError("strip mass exceeds wound mass budget")
    inert.set('mass',str(mass-length*rho));inert.set('diaginertia',fmt(nums(inert,'diaginertia')*(mass-length*rho)/mass))
    def segment(body,i,span,centre):
        # A small edge overlap covers joints even at the maximum permitted bend.
        excess=math.tan(law['max_bend_rad'])*t/2
        E.SubElement(body,'geom',name='section_'+str(i),type='box',size=fmt([span/2+excess,w/2,t/2]),
            pos=fmt([centre,0,0]),contype='2',conaffinity='1',group='3',rgba='.02 .5 .8 .25',friction='.38 .0001 .00001',
            solref='.0015 1',solimp='.97 .999 .0005',condim='3')
        E.SubElement(body,'geom',type='box',size=fmt([span/2+.00002,w/2,max(.00015,rec['layer']/2)]),
            pos=fmt([centre,0,0]),contype='0',conaffinity='0',group='1',rgba='.84 .84 .8 1')
    def inertia(body,span,centre):
        z=rho*span
        E.SubElement(body,'inertial',pos=fmt([centre,0,0]),mass=str(z),diaginertia=fmt(z/12*np.array([w*w+t*t,span*span+t*t,span*span+w*w])))
    eq=x.find('./equality/joint[@joint1="'+rec['feed']+'"]')
    if sliding:
        n=max(0,n-1);rem=length-n*h
        # Two overlapping guide plates cover the stroke while a new link feeds in.
        base=E.SubElement(b,'body',name='guide',pos=fmt(orig+[rem,0,0]))
        feed.set('ref',str(length));base.append(feed)
        R=rec['radius'];a=rec['layer']/(4*math.pi)
        initial=2*length/(R+math.sqrt(R*R-4*a*length))
        drum.set('ref',str(initial))
        eq.set('polycoef',fmt([0,R-2*a*initial,-a,0,0]))
        inertia(base,rem,-rem/2)
        segment(base,'sliding',h,-h/2)
        if length>=h:segment(b,'stationary',h,h/2)
        origin=np.zeros(3);parent=base
    else:
        drum_body.remove(drum);x.find('equality').remove(eq)
        for e in list(x.find('actuator')):
            if e.get('joint') in (rec['feed'],rec['drum']):x.find('actuator').remove(e)
        origin=orig;parent=b
    for i in range(n):
        body=E.SubElement(parent,'body',name='span_'+str(n-i),pos=fmt(origin if i==0 else [h,0,0]))
        inertia(body,h,h/2)
        for label,axis,EI in [('bend','0 1 0',law['EI_weak_Nm2']),('edge','0 0 1',law['EI_strong_Nm2'])]:
            k=EI/h;r=law['max_bend_rad']
            E.SubElement(body,'joint',name=label+'_'+str(n-i),type='hinge',axis=axis,
                stiffness=str(k),damping=str(k*law['viscous_time_s']),range=fmt([-r,r]),limited='true',
                solreflimit='.002 1',armature=str(k*(law['dt']*1.8)**2))
        segment(body,n-i,h,h/2);parent=body
    tip.set('pos',fmt([h if n else 0,0,0]));parent.append(tip)
    x.find('option').attrib.update(timestep=str(law['dt']),integrator='implicitfast',gravity='0 0 -9.81')
    x.find('statistic').attrib.update(center=fmt(orig+[length*.44,0,0]),extent=str(.25+length))
    if dst:move_meshes(x,source,dst);save(x,dst)
    else:absolute_meshes(x,source)
    return x,dict(n=n,step=h,width=w,origin=orig,thickness=t,length=length,tip=rec['exit_body'])
def compile_tree(root):
    return mj.MjModel.from_xml_string(E.tostring(root,encoding='unicode'))
def sampling(m,d,info):
    a=m.body('span_'+str(info['n'])).id
    b=m.body(info['tip']).id
    return d.xpos[a:b+1].copy()
def trial(source,rec,law,length,fraction=None,disabled=False,factor=1,time=.45,trace=True):
    x,u=build(source,rec,law,length,fixed_root=True)
    h=u['step'];n=u['n'];o=u['origin']
    if not fraction is None:
        # Place an independent support roller below the nominal ribbon, perpendicular to the feed.
        r=min(.025,length*.02)
        z=min(length*.02,.05)
        E.SubElement(x.find('worldbody'),'geom',type='capsule',name='roller',size=fmt([r,u['width']*1.7]),
            pos=fmt(o+[fraction*length,0,-z-r]),euler='1.5707963268 0 0',solref='.0015 1',
            contype='0' if disabled else '1',conaffinity='0' if disabled else '1')
    m=compile_tree(x);m.opt.timestep/=factor;dt=m.opt.timestep
    d=mj.MjData(m);mj.mj_forward(m,d)
    q=[];depth=0.;hits=0.;force=0.;peak=0.;touched=set();bad=False
    obstacle=m.geom('roller').id if fraction is not None else -1
    idx=[m.geom('section_'+str(i)).id for i in range(1,n+1)]
    F=np.zeros(6)
    for i in range(round(time/dt)+1):
        if i%round(.0125/dt)==0:
            mj.mj_forward(m,d);nodes=sampling(m,d,u)
            if trace:q.append(np.round(nodes,7))
        if i==round(time/dt):break
        mj.mj_step(m,d)
        if d.ncon:
            for c in range(d.ncon):
                a,b=d.contact[c].geom
                if obstacle in (a,b) and (a in idx or b in idx):
                    hits+=1;depth=max(depth,-d.contact[c].dist);touched.add(m.geom(int(b if a==obstacle else a)).name)
                    mj.mj_contactForce(m,d,c,F);force=max(force,float(F[0]))
        peak=max(peak,float(abs(d.qvel).max()))
        if d.time+dt*.5<(i+1)*dt:bad=True;break
    gaps=np.abs(np.linalg.norm(np.diff(nodes,axis=0),axis=1)-h)
    return dict(dt=dt,length=length,n=n,span_error_mm=max(gaps)*1000,support=fraction,disabled=disabled,
        depth_mm=depth*1000,hits=hits,hit_names=sorted(touched),force_N=force,tip_drop_mm=1000*(o[2]-nodes[-1,2]),
        stable=bool(not bad and np.isfinite(nodes).all()),peak_rad_s=peak,nodes=q)


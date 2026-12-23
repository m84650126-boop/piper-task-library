"""MuJoCo contact model derived from the same coordinates as the visual scene.
Run in the project directory with scene.json. Uses only engineering priors."""
import numpy as np, mujoco as mj, json,sys,math,xml.etree.ElementTree as ET
from pathlib import Path as P
D=P.cwd();src=json.loads((D/'scene.json').read_text('utf8'));G=src['groups']
sub=ET.SubElement
def fmt(a):return ' '.join(f'{x:.10g}'for x in a)
def rgba(m):
 h=src['colors'][m];return fmt([int(h[i:i+2],16)/255 for i in (0,2,4)]+[.2 if m=='glass'else 1.])
def xml():
 root=ET.Element('mujoco',model='Counter gallery')
 sub(root,'compiler',angle='radian',autolimits='true')
 sub(root,'option',timestep=str(1/480),integrator='implicitfast',gravity='0 0 -9.81',iterations='80',cone='elliptic')
 vis=sub(root,'visual');sub(vis,'global',azimuth='90',elevation='-6',offwidth='1440',offheight='1080')
 sub(vis,'map',znear='.001',zfar='30');sub(root,'statistic',center='0 0 1.54',extent='5.1')
 world=sub(root,'worldbody');sub(world,'light',pos='-1 -2 3.2',dir='0 1 -1',directional='true',diffuse='.65 .65 .65')
 sub(world,'light',pos='2.3 -1 2.6',dir='-.2 .75 -.95',diffuse='.32 .36 .41',castshadow='false')
 ac=sub(root,'actuator')
 for i,camera in enumerate(json.loads((D/'calibration.json').read_text())['cameras']):
  sub(world,'camera',name='Photo_'+str(i+1),pos=fmt(camera['position']),xyaxes=fmt(np.array(camera['rotation']).T[:2].ravel()),fovy=str(math.degrees(2*math.atan(13.5/camera['lens']))))
 for k,g in G.items():
  b=sub(world,'body',name=k,pos=fmt(g['p']))
  t=g['kind']
  if t!='static':
   w,d,h=g['bounds'];mass=g['mass'];cc=(0,0,h*.41)
   if t=='free':sub(b,'freejoint',name=k+'_q')
   if t=='hinge':
    cc=g['collision'][0]['p'];ran=fmt([0,math.radians(g['limit'])])
    sub(b,'joint',name=k+'_q',type='hinge',axis='0 0 '+str(g['direction']),range=ran,damping='1.9',frictionloss='.045',armature='.003')
    sub(ac,'position',name=k+'_act',joint=k+'_q',kp='59',kv='11',ctrlrange=ran,forcerange='-12 12')
   sub(b,'inertial',mass=str(mass),pos=fmt(cc),diaginertia=fmt(mass*np.array([d*d+h*h,w*w+h*h,w*w+d*d])/12))
  for n,c in enumerate(g['collision']):
   sz=np.array(c['size'],float);sz[-1]/=2
   if c['kind']=='box':sz[:2]/=2
   sub(b,'geom',name=k+'_'+str(n),pos=fmt(c['p']),type=c['kind'],size=fmt(sz),euler=fmt(c['rot']),rgba=rgba(c['material']),solref='.006 1',solimp='.97 .999 .001',friction='.48 .003 .00015',group='0')
 ET.indent(root);ET.ElementTree(root).write('contact.xml',encoding='unicode')
def test():
 m=mj.MjModel.from_xml_path('contact.xml')
 hinges=[k for k,g in G.items()if g['kind']=='hinge'];loose=[k for k,g in G.items()if g['kind']=='free'];names=hinges+loose
 idx=[m.body(k).id for k in names];rpts={};tracks={}
 act=[m.actuator(k+'_act').id for k in hinges];openKeys=['High_03','High_04','Low_09','Low_10']
 assert len(hinges)==24 and len(loose)==8
 for hz in [240,480]:
  m.opt.timestep=1/hz
  for tag in ['rest','open','eachDoor','push','pull']:
   d=mj.MjData(m);mj.mj_forward(m,d);initial=d.xpos[idx].copy()
   penetration=lambda:max([0]+[-1000*c.dist for c in d.contact])
   peak=start=penetration();track=[];peakForce=0
   for i in range(4*hz):
    t=i/hz;d.xfrc_applied[:]=0
    if tag in ('open','eachDoor'):
     u=np.clip(min((t-.18)/.93,(3.25-t)/1.),0,1);a=math.radians(68)*(.5-.5*math.cos(math.pi*u))
     if tag=='eachDoor':d.ctrl[act]=a
     else:
      for k in openKeys:d.ctrl[m.actuator(k+'_act').id]=a
    if tag in ('push','pull')and .5<=t<.7:
     d.xfrc_applied[m.body('Fern_east').id,0]=(1 if tag=='push'else -1)*7.65
    mj.mj_step(m,d);peak=max(peak,penetration());peakForce=max(peakForce,np.max(abs(d.qfrc_constraint)))
    assert np.isfinite(d.qvel).all()and np.isfinite(d.qpos).all()
    if i%(hz//30)==0:track.append(np.c_[d.xpos[idx],d.xquat[idx]].copy())
   v=np.stack(track)
   times=tag+str(hz);tracks[times]=v
   angles=np.degrees(2*np.arccos(np.clip(v[:,:len(hinges),3],-1,1)))
   rpts[times]=dict(initial_overlap_mm=start,peak_overlap_mm=peak,max_travel_mm=float(np.max(np.linalg.norm(v[:,-8:,:3]-initial[-8:],axis=-1))*1000),fern_dx_mm=float((v[-1,-1,0]-initial[-1,0])*1000),max_door_deg=float(angles.max()),min_door_excursion_deg=float(angles.max(axis=0).min()),final_door_deg=float(angles[-1].max()),max_constraint_component=float(peakForce))
   print(times,round(peak,4),round(rpts[times]['fern_dx_mm'],2),round(angles.max(),3))
   if times=='open480':
    (D/'states.json').write_text(json.dumps({k:row.tolist()for k,row in zip(names,v[54])}))
 out=dict(engine=mj.__version__,roles=names,steps_Hz=[240,480],save_hz=30,openKeys=openKeys,results=rpts,warning='Uncalibrated engineering priors, collision proxy only. No target force measurements.',delta={})
 for key in ['rest','open','eachDoor','push','pull']:
  a,b=[tracks[key+str(rate)]for rate in [240,480]]
  out['delta'][key]=dict(end_pos_mm=1000*float(np.linalg.norm(a[-1,:,:3]-b[-1,:,:3],axis=-1).max()),end_angle_deg=float(np.degrees(2*np.arccos(np.clip(abs((a[-1,:,3:]*b[-1,:,3:]).sum(1)),0,1))).max()))
 np.savez_compressed('motion.npz',**tracks)
 (D/'simulation.json').write_text(json.dumps(out,indent=2))
 # Preserve physics-driven frames in a browser-readable representation.
 data=dict(names=names,tracks={k:np.round(v,7).tolist()for k,v in tracks.items()if k.endswith('480')})
 (D/'motion.js').write_text('const motion='+json.dumps(data,separators=(',',':'))+';')
if __name__=='__main__':xml();test()


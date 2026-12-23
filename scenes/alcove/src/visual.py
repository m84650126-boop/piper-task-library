"""Attach the solved Blender/GLB geometry to the MJCF bodies. Run from the package root."""
from pathlib import Path as P
import struct, json, base64, xml.etree.ElementTree as E, numpy as np, cv2, mujoco as mj
from scipy.spatial.transform import Rotation
from collections import defaultdict
from physics import fmt,rgba
u=P('counter.glb').read_bytes()
P('model.js').write_bytes(b'const payload="'+base64.b64encode(u)+b'";')
n=struct.unpack_from('<I',u,12)[0];g=json.loads(u[20:20+n]);buf=u[28+n:]
def read(i):
 a=g['accessors'][i];b=g['bufferViews'][a['bufferView']]
 k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
 assert not b.get('byteStride')
 return np.frombuffer(buf,{5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],count=a['count']*k,offset=b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
def matrix(node):
 if 'matrix'in node:return np.array(node['matrix']).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()*node.get('scale',[1,1,1]);m[:3,3]=node.get('translation',[0,0,0]);return m
yup=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1.]])
def walk(i,m0,pool):
 node=g['nodes'][i];m=m0@matrix(node)
 if 'mesh'in node:
  for a in g['meshes'][node['mesh']]['primitives']:
   fi=read(a['indices']).reshape(-1,3).astype('i4')
   at=a['attributes'];v=read(at['POSITION'])@m[:3,:3].T+m[:3,3]
   uv=read(at['TEXCOORD_0']).copy() if 'TEXCOORD_0'in at else np.zeros((len(v),2))
   uv[:,1]=1-uv[:,1]
   if np.linalg.det(m[:3,:3])<0:fi=fi[:,::-1]
   pool[a['material']].append((v,fi,uv))
 for c in node.get('children',[]):walk(c,m,pool)
xml=E.parse('contact.xml');root=xml.getroot()
root.find('compiler').set('inertiafromgeom','auto')
world=root.find('worldbody')
world.find('light').set('castshadow','false')
world.find('light').set('diffuse','.46 .45 .44')
E.SubElement(root.find('visual'),'headlight',ambient='.39 .39 .4',diffuse='.35 .35 .36',specular='.11 .11 .11')
for x in [-2.5,-.8,.8,2.5]:
 E.SubElement(world,'light',pos=fmt([x,.39,1.90]),diffuse='.53 .46 .36',specular='.13 .12 .11',attenuation='.85 .4 .9',cutoff='77',castshadow='false')
asset=E.SubElement(root,'asset')
bodies={x.get('name'):x for x in root.findall('.//body')}
for e in root.findall('.//geom'):e.set('group','3')
folder=P('mesh');folder.mkdir(exist_ok=True);nf=0;ct=0
for mat in g['materials']:
 name=mat['name'];kwargs={'rgba':rgba(name)}
 p=mat['pbrMetallicRoughness']
 kwargs.update(specular=str(.46 if p.get('metallicFactor',0)>.2 else .16),shininess=str(1-p.get('roughnessFactor',.55)))
 if 'baseColorTexture'in p:
  img=g['images'][g['textures'][p['baseColorTexture']['index']]['source']]
  b=g['bufferViews'][img['bufferView']];off=b.get('byteOffset',0)
  file=folder/(name+'.png')
  assert cv2.imwrite(str(file),cv2.imdecode(np.frombuffer(buf[off:off+b['byteLength']],np.uint8),1))
  E.SubElement(asset,'texture',type='2d',file=str(file.as_posix()),name='tex_'+name)
  kwargs['rgba']='1 1 1 1';kwargs['texture']='tex_'+name
 if name.lower().endswith('led'):kwargs['emission']='1.0'
 E.SubElement(asset,'material',name=name,**kwargs)
for i in g['scenes'][0]['nodes']:
 node=g['nodes'][i]
 if 'camera'in node:continue
 label=node['name'];body=bodies[label];pool=defaultdict(list)
 trans=yup@matrix(node)
 assert np.allclose(trans[:3,3],np.fromstring(body.get('pos'),sep=' '),atol=1e-6)
 trans[:3,3]=0
 for j in node['children']:walk(j,trans,pool)
 for mid,items in pool.items():
  v=np.concatenate([r[0] for r in items]);uv=np.concatenate([r[2] for r in items])
  f=np.concatenate([r[1]+offset for r,offset in zip(items,np.cumsum([0]+[len(r[0]) for r in items]))])
  mat=g['materials'][mid]['name'];key=label+'__'+mat
  # A few isolated decal surfaces are planar. The render-only hull must also be 3D for the compiler.
  if np.linalg.matrix_rank(v-v.mean(axis=0),tol=1e-6)<3:
   normal=np.linalg.svd(v-v.mean(axis=0),full_matrices=False)[-1][-1]
   v=np.r_[v,v[:1]+.00008*normal];uv=np.r_[uv,uv[:1]]
  file=folder/(key+'.msh');nf+=len(f);ct+=1
  with file.open('wb')as fp:
   fp.write(struct.pack('<4i',len(v),0,len(v),len(f)))
   for ar,d in [(v,'<f4'),(uv,'<f4'),(f,'<i4')]:fp.write(ar.astype(d).tobytes())
  E.SubElement(asset,'mesh',name=key,file=file.as_posix(),inertia='shell',smoothnormal='true',maxhullvert='48')
  E.SubElement(body,'geom',name='V_'+key,type='mesh',mesh=key,material=mat,group='1',contype='0',conaffinity='0',density='0')
E.indent(xml);xml.write('simulation.xml',encoding='utf-8')
print(ct,nf,flush=True)
m=mj.MjModel.from_xml_path('simulation.xml');ref=mj.MjModel.from_xml_path('contact.xml')
assert m.nbody==ref.nbody and m.nq==ref.nq
for a in ['body_mass','body_inertia','body_ipos','body_pos','jnt_axis']:assert np.allclose(getattr(m,a),getattr(ref,a))
d=mj.MjData(m);mj.mj_forward(m,d)
assert all(np.isfinite(d.qpos))
print('loaded',m.nbody,m.nq,m.nv,m.ngeom,m.nmesh,m.ntex)
P('meshes.json').write_text(json.dumps(dict(triangles=nf,meshes=ct,ng=m.ngeom,nb=m.nbody,nv=m.nv,nt=m.ntex),indent=2))


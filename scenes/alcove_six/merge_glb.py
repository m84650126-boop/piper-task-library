"""Losslessly join the original binary primitive streams with the settled solver poses."""
from pathlib import Path
import struct,base64,json
from scipy.spatial.transform import Rotation
import numpy as np
D=Path(__file__).resolve().parent
A=D.parent/'alcove'
B=D.parent/'handled5_v3'/'inputs'
def read(p):
    b=p.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    return json.loads(b[20:20+n]),bytearray(b[28+n:])
def save(p,g,b):
    g['buffers']=[dict(byteLength=len(b))]
    h=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode('utf8')
    h+=b' '*((-len(h))%4)
    p.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(h)+len(b),len(h),0x4e4f534a)+h+struct.pack('<II',len(b),0x004e4942)+b)
def pose(k):
    a=data[k];return np.array([a[0],a[2],-a[1]]),Rotation.from_quat([a[4],a[6],-a[5],a[3]])
def build(original):
    if original:g,b=read(A/'counter.glb')
    else:g,b=dict(asset=dict(version='2.0'),scenes=[dict(nodes=[])],scene=0,extensionsUsed=[]),bytearray()
    fields=['nodes','meshes','materials','bufferViews','accessors']
    for f in fields:g.setdefault(f,[])
    for name,root in [('mug','Mug'),('fork','Fork'),('tape','Cassette'),('stripper','FixedJaw'),('bolt','Bolt'),('nut','Nut')]:
        q,v=read(B/(name+'.glb'))
        g['extensionsUsed']=sorted(set(g['extensionsUsed']+q.get('extensionsUsed',[])))
        nn,nm,nmat,nv,na=[len(g[f]) for f in fields]
        for a in q['accessors']:a['bufferView']+=nv
        for view in q['bufferViews']:view['byteOffset']=view.get('byteOffset',0)+len(b)
        for obj in q['nodes']:
            if 'children'in obj:obj['children']=[id+nn for id in obj['children']]
            if 'mesh'in obj:obj['mesh']+=nm
        for mat in q['materials']:mat['name']=root+' / '+mat['name']
        for mesh in q['meshes']:
            for part in mesh['primitives']:
                if 'indices'in part:part['indices']+=na
                if 'material'in part:part['material']+=nmat
                for key in part['attributes']:part['attributes'][key]+=na
        for f in fields:g[f].extend(q[f])
        b.extend(v)
        selected={q['nodes'][idx]['name']:idx+nn for idx in q['scenes'][0]['nodes']}
        parent=g['nodes'][selected[root]]
        g['scenes'][0]['nodes'].append(selected[root])
        pos,rot=pose(root)
        parent.update(translation=pos.tolist(),rotation=rot.as_quat().tolist())
        for sub,idx in selected.items():
            if sub==root:continue
            if sub.startswith('Blade') and int(sub[-2:])>=5:continue
            key='span_'+str(int(sub[-2:])) if sub.startswith('Blade') and sub!='Blade00' else sub
            o=g['nodes'][idx]
            if key!='ReturnCoil':
                p,r=pose(key)
                o.update(translation=rot.inv().apply(p-pos).tolist(),rotation=(rot.inv()*r).as_quat().tolist())
            parent.setdefault('children',[]).append(idx)
    # Remove out-of-scene, unexposed folded strip sections from the node table.
    live=set()
    def walk(i):
        live.add(i)
        for j in g['nodes'][i].get('children',[]):walk(j)
    for i in g['scenes'][0]['nodes']:walk(i)
    remap={v:i for i,v in enumerate(sorted(live))}
    g['nodes']=[g['nodes'][i]for i in sorted(live)]
    for node in g['nodes']+g['scenes']:
        for key in ['nodes','children']:
            if key in node:node[key]=[remap[i]for i in node[key]]
    p=D/('counter.glb'if original else 'six.glb')
    save(p,g,b)
    print(p.name,len(g['nodes']),len(g['scenes'][0]['nodes']),len(b))
    if original:(D/'model.js').write_bytes(b'const payload="'+base64.b64encode(p.read_bytes())+b'";')
if __name__=='__main__':
    data=json.loads((D/'settled.json').read_text('utf8'))
    build(False);build(True)


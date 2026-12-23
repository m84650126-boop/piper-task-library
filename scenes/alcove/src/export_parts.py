"""Extract one GLB and one MuJoCo scene per articulated or movable object, with the original local axes."""
from pathlib import Path
from copy import deepcopy
import json, struct, hashlib, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets'

def read_glb(file):
    b = file.read_bytes()
    assert b[:4] == b'glTF' and struct.unpack_from('<I', b, 8)[0] == len(b)
    n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20+n]), b[28+n:]

def write_glb(src, buf, index, dest):
    data = bytearray()
    dst = dict(asset=src['asset'], scene=0, scenes=[dict(nodes=[0])])
    seen = {}
    def use(kind, old):
        if (kind,old) in seen:
            return seen[kind,old]
        a = dst.setdefault(kind, [])
        idx = len(a)
        seen[kind,old] = idx
        o = deepcopy(src[kind][old])
        a.append(o)
        def move(key, group):
            if key in o:
                o[key] = use(group, o[key])
        if kind == 'nodes':
            move('mesh','meshes')
            if 'children' in o:
                o['children'] = [use('nodes', j) for j in o['children']]
        if kind == 'meshes':
            for p in o['primitives']:
                p['indices'] = use('accessors', p['indices'])
                p['material'] = use('materials', p['material'])
                p['attributes'] = {k:use('accessors',j) for k,j in p['attributes'].items()}
        if kind == 'materials':
            def textures(mapping):
                for k,v in mapping.items():
                    if k.endswith('Texture') and isinstance(v,dict):
                        v['index'] = use('textures',v['index'])
                    elif isinstance(v,dict):
                        textures(v)
            textures(o)
        if kind == 'textures':
            move('source','images')
            move('sampler','samplers')
        if kind in ('images','accessors'):
            move('bufferView','bufferViews')
        if kind == 'bufferViews':
            start = o.get('byteOffset',0)
            data.extend(bytes(-len(data)%4))
            o['byteOffset'] = len(data)
            data.extend(buf[start:start+o['byteLength']])
        return idx
    assert use('nodes',index)==0
    dst['nodes'][0].pop('translation',None)
    extensions = sorted({s for m in dst['materials'] for s in m.get('extensions',{})})
    if extensions:
        dst['extensionsUsed'] = extensions
    dst['buffers'] = [dict(byteLength=len(data))]
    data.extend(bytes(-len(data)%4))
    meta = json.dumps(dst,ensure_ascii=False,separators=(',',':')).encode('utf8')
    meta += b' '*(-len(meta)%4)
    dest.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(meta)+len(data),len(meta),b'JSON') + meta
                     + struct.pack('<I4s',len(data),b'BIN\0') + data)
    copy, binary = read_glb(dest)
    for (kind,old),new in seen.items():
        if kind!='bufferViews': continue
        def span(view,b):
            start = view.get('byteOffset',0)
            return b[start:start+view['byteLength']]
        assert span(src[kind][old],buf) == span(copy[kind][new],binary)
    return sum(copy['accessors'][p['indices']]['count']//3 for m in copy['meshes'] for p in m['primitives'])

def write_xml(src, name, dest):
    root = ET.Element('mujoco',model=name)
    root.extend(deepcopy(src.find(k)) for k in ('compiler','option'))
    asset = ET.SubElement(root,'asset')
    body = deepcopy(src.find(f"./worldbody/body[@name='{name}']"))
    body.set('pos','0 0 0')
    mesh = {g.get('mesh') for g in body.findall('geom')}
    mat = {g.get('material') for g in body.findall('geom')}
    tex = {m.get('texture') for m in src.findall('./asset/material') if m.get('name') in mat}
    for elem in src.find('asset'):
        if elem.get('name') not in {'mesh':mesh,'material':mat,'texture':tex}[elem.tag]:
            continue
        part = deepcopy(elem)
        if 'file' in part.attrib:
            part.set('file','../'+part.get('file'))
        asset.append(part)
    ET.SubElement(root,'worldbody').append(body)
    act = src.find(f"./actuator/position[@joint='{name}_q']")
    if act is not None:
        ET.SubElement(root,'actuator').append(deepcopy(act))
    ET.indent(root)
    ET.ElementTree(root).write(dest,encoding='utf-8')

def main():
    OUT.mkdir(exist_ok=True)
    g,buf = read_glb(ROOT/'counter.glb')
    xml = ET.parse(ROOT/'simulation.xml')
    groups = json.loads((ROOT/'scene.json').read_text())['groups']
    manifest = {}
    for i in g['scenes'][0]['nodes']:
        k = g['nodes'][i]['name']
        if k not in groups or groups[k]['kind']=='static':
            continue
        item = groups[k]
        glb, mjcf = OUT/(k+'.glb'), OUT/(k+'.xml')
        faces = write_glb(g,buf,i,glb)
        write_xml(xml,k,mjcf)
        manifest[k]=dict(kind=item['kind'],mass_prior_kg=item['mass'],source_position_xyz_m=item['p'],
                         triangles=faces,glb=glb.name,mjcf=mjcf.name)
    assert len(manifest)==32
    (OUT/'inventory.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print(len(manifest),'parts')
if __name__=='__main__':
    main()


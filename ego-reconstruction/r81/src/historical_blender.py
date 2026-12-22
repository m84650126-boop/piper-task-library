"""Run the supplied R6/R8 builder unaltered except for device selection. Rerender from immutable saved files."""
import bpy,json,sys,os,hashlib
from pathlib import Path
from mathutils import Matrix
p=bpy.context.preferences.addons['cycles'].preferences
def gpu(scene):
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if not any(d.use for d in p.devices):raise RuntimeError('No OptiX device')
    scene.cycles.device='GPU'
argv=sys.argv[sys.argv.index('--')+1:]
if argv[0]!='rerender':
    f=Path('agent',argv[0]+'.py')
    code=f.read_text().replace("s.render.engine='CYCLES';","s.render.engine='CYCLES';gpu(s);")
    sys.argv=[str(f)]+argv[1:]
    sys.path.insert(0,str(f.absolute().parent))
    exec(compile(code,str(f),'exec'),{'__name__':'__main__','__file__':str(f),'gpu':gpu})
else:
    is6=argv[1]=='r6'
    for case in (['bottles'] if is6 else ['books','toys']):
        d=Path('results/sim' if is6 else 'results/'+case+'/release').resolve()
        q=json.loads((d/'spec.json').read_text())
        if is6 and len(argv)>2:
            q['views']=json.loads(Path(argv[2]).read_text());case='release'
        out=Path('checks',case).resolve();out.mkdir(parents=True,exist_ok=True)
        seal={x.name:hashlib.sha256(x.read_bytes()).hexdigest()for x in d.iterdir()if x.suffix in ['.blend','.json','.usdc']}
        (out/'binding.json').write_text(json.dumps(seal))
        for j,state in enumerate(['start','end']):
            path=d/('scene.blend' if is6 else state+'.blend')
            bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;gpu(s)
            s.cycles.samples=10;s.render.resolution_percentage=100;s.render.use_stamp=False
            if is6:
                for name,v in q['poses'][state].items():
                    o=bpy.data.objects[name];o.location=v['xyz'];o.rotation_mode='QUATERNION';o.rotation_quaternion=Matrix(v['R']).to_quaternion()
            for side in ['left','right']:
                key=side+'_'+str([2,1040][j]) if is6 else state+'_1_'+side
                if case=='release':key=side+'_'+str([5,1037][j])
                v=q['views'][key];cam=s.camera
                cam.matrix_world=Matrix(v['T'])@Matrix.Diagonal((1.,-1.,-1.,1.))
                cam.data.lens=v['K'][0][0]*36/1920
                bpy.context.view_layer.update()
                s.render.filepath=str(out/(key+'.png'));bpy.ops.render.render(write_still=True)
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal[path.name]

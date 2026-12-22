"""Optional fresh model handoff for a prepared scene. NO implicit API, privileged shell, or eval of proposals."""
from repair import *
import re,base64,tempfile
def require(x,msg):
 if not x:raise ValueError(msg)
def check(p,req):
 require(type(p)==dict and set(p)<=set('parent evidence colors roughness lamps surface struct'.split()),'unknown operation')
 require(p.get('parent')==req['parent'],'stale proposal')
 require(isinstance(p.get('evidence'),str)and 4<=len(p['evidence'])<=4096,'evidence required')
 for k in ['colors','roughness']:
  require(type(p.get(k,{}))==dict and set(p.get(k,{}))<=set(req['materials']),'material')
 for rgb in p.get('colors',{}).values():require(isinstance(rgb,str) and re.fullmatch('[a-fA-F0-9]{6}',rgb),'rgb')
 def number(x,lo,hi):return type(x)in [int,float]and lo<=x<=hi
 for v in p.get('roughness',{}).values():require(number(v,.01,1),'roughness')
 require(number(p.get('lamps',1),.45,1.45),'power')
 require(p.get('surface')in [None]+req['surfaces'],'unregistered texture patch')
 for a in p.get('struct',[]):
  require(set(a)=={'target','from','size','position'} and a['target']in req['boxes'],'static box only')
  require(a['from']==req['boxes'][a['target']]['position'],'stale anchor')
  require(len(a['size'])==len(a['position'])==3 and all(number(v,.00001,2) for v in a['size']),'box size')
  require(all(number(d,l-.15,l+.15)for d,l in zip(a['position'],a['from'])),'box shift')
def observe(v):
 require(__debug__ and re.fullmatch('v[0-9]+',v) and not P('selection.json').exists(),'invalid parent or sealed')
 b=freeze(v);d=path(v);w=read(d/'world.json');q=read(d/'registration.json');cfg=read(d/'recipe.json')
 require(b['registration']==w['registration'],'unbound textures')
 require(set(cfg['views'])<=set(q['train'])and not set(q['train'])&set(q['reserved']),'frame leak')
 ids=[p['id']for p in w['parts']];contacts={p['id']for p in w['contacts']}
 boxes={p['id']:{k:p[k]for k in ['position','size']} for p in w['parts'] if p['kind']=='box'and not p['body']and p['id']not in contacts and ids.count(p['id'])==1}
 req=dict(parent=b['mesh'],scores=stats(v),materials=sorted(set(z['material']for z in w['parts'])),boxes=boxes,recipe=cfg,pairs=[],surfaces=[])
 for name,keys in [('continue-seam',{'print'}),('repeat-grout',{'granite','tile'})]:
  if keys<=set(q['atlases']):req['surfaces'].append(name)
 for i in cfg['views']:
  files=[P('cache')/w['case']/f'left_{i}.png',d/f'left_{i}.png']
  req['pairs'].append(dict(frame=i,reference=base64.b64encode(files[0].read_bytes()).decode(),render=base64.b64encode(files[1].read_bytes()).decode()))
 req['instruction']='Compare every same-camera PNG pair, scan entire borders and upper background. Ignore hands and changed poses. Cite frame numbers and visible defects. Return one JSON object: parent, evidence, optional colors (hex), roughness, lamps multiplier, registered surface, struct [{target,from,position,size}] from boxes. Never invent a score or modify cameras, contacts or tests.'
 return req
def step(v,to,argv=None,recorded=None):
 require(to in ['v1','v2']and int(v[1:])<int(to[1:]),'outside two-pass protocol')
 req=observe(v)
 if argv:
  with tempfile.TemporaryDirectory() as d:
   output=subprocess.run(argv,cwd=d,input=json.dumps(req),capture_output=True,check=True,timeout=600,text=True).stdout
   require(len(output)<65536,'proposal size');p=json.loads(output)
 else:
  require(recorded is not None,'local evaluator required')
  p=dict(recorded,parent=req['parent'])
 check(p,req)
 save('logs/request_'+to+'.json',{k:v for k,v in req.items()if k!='pairs'})
 try:new=propose(v,to,p)
 except Exception:resume(v);raise
 P('active.txt').write_text(new)
 return new
if __name__=='__main__':
 if sys.argv[1]=='replay':
  step('v0','v1',recorded=read(P(os.environ['EGO_DECISIONS'])/'decisions.json')[read('world.json')['case']])
 elif sys.argv[1]=='live'and len(sys.argv)>2:
  v='v0'
  for n in ['v1','v2']:v=step(v,n,argv=sys.argv[2:])
 else:raise ValueError('choose replay or live /absolute/path/to/trusted-local-model-adapter')

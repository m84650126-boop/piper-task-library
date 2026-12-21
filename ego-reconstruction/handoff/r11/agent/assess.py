"""Blind reviewer helper. Run from the assigned folder, first lock, later score."""
from pathlib import Path
import hashlib,json,sys,csv
from statistics import mean
P=Path.cwd()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def seal(name,files):
 with open(name,'x',encoding='utf-8')as f:
  for p in files:f.write(sha(p)+'  '+p.as_posix()+'\n')
keys=['E','G','S','M','R','X'];dim=['实体','几何','支撑','材质','结构','跨视角'];weights=[25,20,15,10,15,15];views=['1L','1R','2L','2R']
def rows(f):return [x for x in csv.reader(open(f,encoding='utf-8-sig'),delimiter='\t') if x]
ref=rows('ref.tsv');assert all(len(r)==5 and r[1] in keys and r[2] in ['1','3'] for r in ref)
assert len(set(r[0] for r in ref))==len(ref)
for id,k,w,mask,item in ref:
 assert set(mask)<=set('01') and '1'in mask and (k=='X'or len(mask)==4),id
if sys.argv[1]=='lock':
 assert len(list(Path('reference').glob('*.jpg')))==8
 seal('ref_seal.txt',[Path('ref.md'),Path('ref.tsv'),*sorted(Path('reference').glob('*'))]);print('locked',len(ref));quit()
for line in Path('ref_seal.txt').read_text().splitlines():
 h,p=line.split('  ');assert sha(Path(p))==h
def score(code):
 claim=json.loads(Path(code+'.json').read_text(encoding='utf-8-sig'))
 a=rows(code+'.tsv');assert len(a)==len(ref),(code,len(a),len(ref))
 items=[]
 for (id,k,w,mask,item),z in zip(ref,a):
  assert len(z)==3 and z[0]==id and len(z[1])==len(mask),(id,z)
  assert all(x in ('012' if y=='1'else '-') for x,y in zip(z[1],mask)),(id,z,mask)
  v=[int(x)/2 if x!='-'else None for x in z[1]]
  items.append(dict(id=id,dim=k,w=int(w),scores=v,mean=mean(x for x in v if x!=None),criterion=item,note=z[2]))
 def calc(k,i=None):
  num=den=0
  for r in items:
   if r['dim']!=k:continue
   a=r['mean'] if i is None else r['scores'][i]
   if a!=None:num+=a*r['w'];den+=r['w']
  if k=='E':
   for a in claim['extra']:
    if i is None or a['mask'][i]=='1':den+=a['w']
  assert den>0
  return num/den*100
 d=[calc(k) for k in keys];v=[sum(calc(k,i)*w for k,w in zip(keys[:5],weights))/85 for i in range(4)]
 total=sum(a*w for a,w in zip(d,weights))/100
 ok=claim['sufficient'] and not claim['major'] and total>=85 and d[0]>=90 and min(d)>=75 and min(v)>=70
 Path(code+'_items.json').write_text(json.dumps(items,indent=1,ensure_ascii=False),encoding='utf8')
 return dict(total=total,dimensions=dict(zip(dim,d)),views=dict(zip(views,v)),major=len(claim['major']),reason=claim['reason'],sufficient=claim['sufficient'],**{'pass':bool(ok)})
a,b=[score(c)for c in 'JQ']
def winner():
 if not (a['sufficient'] and b['sufficient']):return 'unknown'
 for x,y,t in [(a['pass'],b['pass'],1),(-a['major'],-b['major'],1),(a['total'],b['total'],3)]+[(a['dimensions'][k],b['dimensions'][k],5) for k in ['实体','结构','支撑','跨视角','几何','材质']]:
  if abs(x-y)>=t:return 'J'if x>y else 'Q'
 return 'tie'
s=dict(J=a,Q=b,winner=winner())
print(json.dumps(s,ensure_ascii=False,indent=2))
if sys.argv[1]=='finish':
 if Path('score_seal.txt').exists():raise FileExistsError()
 Path('summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf8')
 files=[Path(x) for x in ['ref_seal.txt','summary.json','review.md']]
 for c in 'JQ':
  files.extend(Path(c+s)for s in ['.tsv','.json','_items.json']);files.extend(sorted(Path(c).glob('*.jpg')))
 seal('score_seal.txt',files)

"""Carry over original shared cameras verbatim. Only sub-ULP ordering drift is permitted."""
from pathlib import Path
import json,sys,shutil,numpy as np
root=Path.cwd()
def compare(a,b):
 if isinstance(a,dict):
  assert a.keys()==b.keys();return max(compare(a[k],b[k])for k in a)
 if isinstance(a,list):
  assert len(a)==len(b);return max(compare(x,y)for x,y in zip(a,b))
 if a==b:return 0.
 return abs(a-b)
d=root/'results/shelf';p=d/'repair/spec.json'
new=json.loads(p.read_text(encoding='utf8'));old=json.loads((d/'base/spec.json').read_text(encoding='utf8'))
r=root/'rounds'/('r'+sys.argv[1])/'shelf'
assert not (r/'locked').exists()
for k in ['axes','poses','bodies']:assert new[k]==old[k]
err=compare(new['views'],old['views'])
assert err<=np.finfo(float).eps
new['views']=old['views']
new['local_canonicalization']=dict(raw_view_max_abs=err,source='predecessor spec (exact); all independent render cameras taken verbatim from shared base')
p.write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf8')
shutil.copyfile(p,r/'repair/spec.json')
print('camera serialization',err)

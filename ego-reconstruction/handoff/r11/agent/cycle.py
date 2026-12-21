"""Select per-object corrections from the last locked audit, never from active test pixels."""
from stereo import *
def revise(plan,stage):
 k=plan['case'];n=int(os.getenv('ROUND_ID','1'))
 path=A/'seed/next.json' if n==1 else A/f'queue/{k}_{n-1}.json'
 feedback=read(path)[k];issues=feedback['issues'];required=sorted(set(x['dim'] for x in issues))
 assert issues and ('E'in required or 'M'in required or n>1)
 if k=='blanket':
  from woven import fix_bed
  fix_bed(n)
 else:
  from stock import fix_stock
  fix_stock(n)
 if n>1:
  for rid in range(2,n+1):
   __import__(k+'_patch'+str(rid)).apply(plan,read(A/f'queue/{k}_{rid-1}.json')[k])
 names=[o['name'] for o in plan['shapes']]
 assert len(names)==len(set(names))
 plan['cycle']=dict(iteration=n,source=str(path.relative_to(A)),fingerprint=sha(path),priorities=feedback['priorities'],lost_checks=len(issues),counts={a:sum(x['dim']==a for x in issues) for a in required},changed=[])
 old={r['name'] for r in read(A/'results'/k/'base/spec.json')['shapes']}
 plan['cycle']['changed']=[s for s in names if s not in old]
 plan['cycle']['retired']=sorted(old-set(names))

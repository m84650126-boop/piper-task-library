from repair import *
def lock():
 v=P('active.txt').read_text().strip();b=freeze(v);s=read('state.json')
 assert s['world']==b['world']==sha('world.json') and s['trace']==sha('traces.npz') and s['usd']==sha('physics.usdc')
 assert sha('registration.json')==b['registration']and sha('recipes/'+v+'.json')==b['recipe']
 record=dict(active=v,binding=b,state=sha('state.json'),protocol=sha('protocol.json'),solver=s['all_pass'],visual_gate='PENDING_INDEPENDENT',physics_gate='BLOCK_UNMEASURED',release=False)
 if P('selection.json').exists():assert read('selection.json')==record
 else:save('selection.json',record)
 return v
if __name__=='__main__':
 v=lock()
 for code,out in [('reveal','_empty'),('play','_lift'),('audit',None)]:
  q=read('registration.json')
  names=['left_0'+out] if out else [eye+'_'+str(i) for i in q['reserved'][:2] for eye in ['left','right']]
  if not all((path(v)/(name+'.png')).exists()for name in names):render(v,code)
  assert all((path(v)/(name+'.png')).exists()for name in names)
  assert lock()==v
 print('sealed',v)

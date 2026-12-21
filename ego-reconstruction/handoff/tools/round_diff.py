"""Read-only R27 triage. Compare actual recipes, controller changes and separate gate outcomes.
NO pixel evaluation, independent verification or certification is performed.
"""
import argparse, hashlib, json
from pathlib import Path

def inspect(root):
    previous = None
    used = set()
    for d in sorted(root.glob('round[0-9]*'),key=lambda t:int(t.name[5:])):
        def get(name):
            return json.loads((d/(name+'.json')).read_text('utf8'))
        recipe,scene,audit = map(get,['recipe','scene','audit'])
        sha = hashlib.sha256((d/'scene.json').read_bytes()).hexdigest()
        if sha != audit['scene'] or sha != get('sim/active')['scene']:
            raise ValueError('scene binding '+d.name)
        frames = set(audit['frames'])
        if len(frames)!=3 or used & frames:
            raise ValueError('bad or repeated holdout '+d.name)
        used |= frames
        values = {k:recipe[k] for k in ['layers','lights','shape']}
        values.update(controller=get('policy')['controller'], q0=scene['q0'], mounts=scene['mounts'],
                      selected=get('params')['selected'])
        changes = None if previous is None else [k for k,v in values.items() if previous[k]!=v]
        previous = values
        active = get('sim/active')
        yield dict(round=d.name, frames=sorted(frames),changed_from_previous=changes,
                   static=audit['static'], visual=audit['visual']['status'],physical=audit['physical']['status'],
                   active_clean=active['clean'],eligible=audit['eligible'])

if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run',type=Path,help='Directory containing complete roundN directories')
    rows = list(inspect(ap.parse_args().run))
    if not rows:
        ap.error('No rounds')
    print(json.dumps(rows,ensure_ascii=False,indent=2))

"""R26 laptop research harness. No command is sent to a physical device."""
from common import *
import argparse
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['build','review','reveal','audit','movie','lab','verify'])
    p.add_argument('root',type=Path)
    for arg in ['plan','rig','priors','equipment']:p.add_argument('--'+arg,type=Path)
    a=p.parse_args();root=a.root.resolve()
    if a.action=='build':
        from initial import build
        from assemble import assemble
        from simulate import suite
        from export import export
        from audit import review_packet
        require(all(getattr(a,v) for v in ['plan','rig','priors']),'supply --plan --rig --priors')
        build(a.plan,root)
        assemble(root,a.rig,a.priors,a.equipment)
        suite(root,root/'dynamics')
        export(root)
        review_packet(root,True)
    if a.action in ('review','reveal'):
        from audit import review_packet
        review_packet(root,a.action=='review')
    if a.action=='movie':
        from agent import blender
        blender(str(HERE/'movie.py'),root/'play/job.json')
    if a.action=='audit':
        from audit import audit
        if not audit(root)['admitted']:raise SystemExit(3)
    if a.action=='lab':
        from identify import synthetic
        synthetic(root,root/'lab')
    if a.action=='verify':
        from verify import verify
        print(verify(root))
if __name__=='__main__':main()

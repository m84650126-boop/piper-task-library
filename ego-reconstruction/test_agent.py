"""Offline regression tests. No external data."""
import unittest,tempfile,json,os
from pathlib import Path
import numpy as np
import lab,review,demo,rebuild,gates

class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.file=demo.create(self.root/'sensor')
        self.data=review.read(self.file)
        self.out=self.root/'output'
    def update(self):
        self.file.write_text(json.dumps(self.data),'utf8')
    def test_analytic(self):
        f=lab.fit(self.file,self.out)
        np.testing.assert_allclose(list(f['parameters'].values()),demo.TRUTH,rtol=.001)
        result=lab.evaluate(self.file,self.out)
        self.assertTrue(result['agreement'])
        self.assertFalse(result['eligible'])
    def test_seal(self):
        root=self.root
        asset=self.file.parent/'fixture.txt'
        cert=root/'test_instrument.json'
        review.save(cert,dict(drive='load_cell',serial='MOCK',operator='unit test',calibrated_at='MOCK',
             tare_verified=True,time_sync_verified=True,record='sensor/fixture.txt'))
        self.data.update(kind='controlled',instrument_file=cert.name)
        session=root/'session.json'
        for row in self.data['trials']:
            row['file']='sensor/'+row['file']
        self.file=root/'lab.json'
        review.save(session,self.data)
        lab.seal(session,asset)
        lab.validate(self.file)
        asset.write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'record mismatch'):lab.validate(self.file)
    def test_human(self):
        self.data['free_of_hand_contact']=False
        self.update()
        with self.assertRaisesRegex(ValueError,'effort'):lab.validate(self.file)
    def test_duplicate(self):
        self.data['trials'][3]['capture']=self.data['trials'][0]['capture']
        self.update()
        with self.assertRaisesRegex(ValueError,'reuse'):lab.validate(self.file)
    def test_numeric_copy(self):
        a,b=[self.data['trials'][i] for i in [0,3]]
        f=self.file.parent/b['file'];f.write_bytes((self.file.parent/a['file']).read_bytes()+b'\n')
        b['sha256']=review.sha(f);self.update()
        lab.fit(self.file,self.out)
        with self.assertRaisesRegex(ValueError,'leakage'):lab.evaluate(self.file,self.out)
    def test_fit_never_reads_test(self):
        (self.file.parent/self.data['trials'][3]['file']).write_bytes(b'inaccessible')
        lab.fit(self.file,self.out)
        with self.assertRaisesRegex(ValueError,'changed'):lab.evaluate(self.file,self.out)
    def test_rank(self):
        with self.assertRaisesRegex(ValueError,'rank'):lab.solve([(np.ones((12,3)),np.ones(12))])
    def test_split_and_binding(self):
        p=self.root/'render';p.mkdir()
        (p/'final.blend').write_bytes(b'fake fixture')
        d=dict(asset_sha256=review.sha(p/'final.blend'),train=[2],samples=1,prior_reviews=[3],
               views=[dict(frame=i,c2w=np.eye(4).tolist(),size=[50,50],K=[50,50,25,25]) for i in (4,5,6)])
        review.save(p/'job.json',d)
        review.validate(self.root)
        d['prior_reviews']=[4]
        (p/'job.json').write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,'reused'):review.validate(self.root)
        (p/'final.blend').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'binding'):review.validate(self.root)
    def test_pose(self):
        with self.assertRaisesRegex(ValueError,'nonrigid'):review.rigid(np.diag([1,1,-1,1]))
    def test_thresholds(self):
        d=dict(sufficient=True,major=[],rates=[.9,1,1,1,1,1],views=[70,70,70])
        self.assertTrue(review.score(d)['passed'])
        d['rates'][1]=.74999
        self.assertFalse(review.score(d)['passed'])
        d['rates']=[.89999,1,1,1,1,1]
        self.assertFalse(review.score(d)['passed'])
        pol=review.read(review.ROOT/'policy.json')
        self.assertEqual(gates.visual({},pol['visual'])['status'],'BLOCK')
        self.assertEqual(gates.physical({},pol['physical'],'hinge')['status'],'BLOCK')
    def test_build(self):
        rebuild.build(rebuild.synthetic(self.root/'data'),self.out)
        with np.load(self.out/'mesh.npz') as data:
            self.assertEqual(set(data['labels']),{0,1})
            self.assertFalse(np.ptp(data['labels'][data['faces']],axis=1).any())
    @unittest.skipUnless(os.environ.get('EGO_TEST_NEWTON')=='1','set EGO_TEST_NEWTON=1 for solver replay')
    def test_stage_mock_in_temporary_directory(self):
        # Mock instrument solely for the positive and tamper paths. No real asset or certificate.
        root=self.file.parent
        fixture=root/'fixture.txt'
        cert=root/'mock.json'
        review.save(cert,dict(drive='load_cell',serial='MOCK',operator='unit test',calibrated_at='MOCK',
            tare_verified=True,time_sync_verified=True,record=fixture.name,sha256=review.sha(fixture)))
        self.data.update(kind='controlled',instrument_file=cert.name,instrument_sha256=review.sha(cert))
        self.update()
        lab.fit(self.file,self.out)
        lab.evaluate(self.file,self.out,'newton')
        lab.stage(self.file,self.out,fixture,self.root/'proposal.json')
        self.assertFalse(review.read(self.root/'proposal.json')['scene_pass'])
        path=self.out/'fit.json'
        fit=review.read(path)
        fit['parameters']['mass_kg']*=2
        path.write_text(json.dumps(fit))
        with self.assertRaisesRegex(ValueError,'binding'):lab.stage(self.file,self.out,fixture,self.root/'bad.json')
if __name__=='__main__':unittest.main()

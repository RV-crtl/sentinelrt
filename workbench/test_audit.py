import json,pathlib,tempfile,shutil,unittest
from audit import bundle
ROOT=pathlib.Path(__file__).resolve().parents[1]
NATIVE=ROOT/'evidence/qnx-integration-v06'
class AuditTests(unittest.TestCase):
    def test_reference(self):
        b=bundle(NATIVE,ROOT/'configs/scenarios.srt6',NATIVE,'qnx-msgsend');self.assertEqual(b['verdict'],'PASS');self.assertEqual(sum(map(len,b['records'].values())),768)
    def mutated(self,rel,edit):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)/'run';shutil.copytree(NATIVE,d);f=d/rel;f.write_bytes(edit(f.read_bytes()))
            with self.assertRaises(ValueError):bundle(d,ROOT/'configs/scenarios.srt6',NATIVE,'qnx-msgsend')
    def test_binary(self):self.mutated('sentinel-service',lambda b:b+b'x')
    def test_plan(self):self.mutated('scenarios.srt6',lambda b:b+b'\n')
    def test_trace(self):
        def edit(b):
            rows=b.splitlines();r=json.loads(rows[0]);r['enabled']=1-r['enabled'];rows[0]=json.dumps(r).encode();return b'\n'.join(rows)+b'\n'
        self.mutated('workers-0/integration.jsonl',edit)
    def test_exit(self):self.mutated('workers-0/integration-exit.txt',lambda b:b'2\n')
    def test_missing_records(self):self.mutated('workers-4/integration.jsonl',lambda b:b'\n'.join(b.splitlines()[:-1])+b'\n')
    def test_load_metadata(self):
        def edit(b):
            x=json.loads(b);x['requested_workers']=3;return json.dumps(x).encode()
        self.mutated('workers-4/integration-load.json',edit)
    def test_stderr_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)/'run';shutil.copytree(NATIVE,d);(d/'workers-0/integration-stderr.txt').write_text('diagnostic\n');self.assertEqual(bundle(d,ROOT/'configs/scenarios.srt6',NATIVE,'qnx-msgsend')['verdict'],'REVIEW')
if __name__=='__main__':unittest.main(verbosity=2)

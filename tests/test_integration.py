import copy, pathlib, sys, tempfile, subprocess, unittest
from integration_audit import audit,plan,load
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from generate_scenarios import generate
class IntegrationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=ROOT/'evidence/integration-host-v06';cls.cases=plan(cls.p/'scenarios.srt6');cls.rows=load(cls.p/'workers-0/integration.jsonl')
 def test_actual(self):
  a=audit(self.rows,self.cases,'posix-socketpair');self.assertEqual(a['result'],'PASS');self.assertEqual(a['defect_hits'],2)
 def test_seed(self):
  self.assertEqual(generate(),generate());self.assertNotEqual(generate(),generate(60218));rows,m=generate();self.assertEqual(len(rows),48);self.assertEqual([[int(x) for x in l.split()] for l in (ROOT/'configs/scenarios.srt6').read_text().splitlines()],rows)
 def test_paired(self):
  rows,m=generate();
  for i in range(24):
   p=[rows[x['run']] for x in m if x['pair']==i];self.assertEqual(sorted(x[2] for x in p),[1,2]);self.assertEqual(p[0][3:],p[1][3:])
 def check_mutation(self,key,mutate,predicate=lambda r:True):
  q=copy.deepcopy(self.rows);r=next(x for x in q if predicate(x));r[key]=mutate(r[key]);
  with self.assertRaises(ValueError):audit(q,self.cases,'posix-socketpair')
 def test_bad_enable(self):self.check_mutation('enabled',lambda x:1-x)
 def test_bad_generation(self):self.check_mutation('sensor_generation',lambda x:x+1)
 def test_bad_reply(self):self.check_mutation('sensor_value',lambda x:999,lambda r:r['sensor_result']=='ok')
 def test_bad_timestamp(self):self.check_mutation('decision_us',lambda x:-1)
 def test_bad_identity(self):self.check_mutation('arm',lambda x:1-x)
 def test_truncated(self):
  with self.assertRaises(ValueError):audit(self.rows[:-1],self.cases,'posix-socketpair')
 def test_invalid_plan_native_parser(self):
  with tempfile.TemporaryDirectory() as d:
   pathlib.Path(d,'scenarios.srt6').write_text('0 3 1 0 999\n');r=subprocess.run([str(ROOT/'build/integration-host'),'--regression'],cwd=d,capture_output=True,timeout=3);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
if __name__=='__main__':unittest.main()

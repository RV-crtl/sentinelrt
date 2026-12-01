import copy, pathlib, tempfile, unittest, subprocess
from contract_audit import audit,parse,load
ROOT=pathlib.Path(__file__).resolve().parents[1]
class ContractTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cfg,cls.cases=parse(ROOT/'configs/balanced.srt'); cls.rows=load(ROOT/'evidence/balanced-host.jsonl')
 def check(self,mutate):
  r=copy.deepcopy(self.rows);mutate(r)
  with self.assertRaises(ValueError):audit(r,self.cfg,self.cases,'posix-socketpair')
 def test_three_profiles(self):
  for n in ('balanced','fast','strict'):
   with self.subTest(profile=n):self.assertEqual(audit(load(ROOT/f'evidence/{n}-host.jsonl'),*parse(ROOT/f'configs/{n}.srt'),'posix-socketpair')['result'],'PASS')
 def test_missing(self):self.check(lambda r:r.pop())
 def test_duplicate(self):self.check(lambda r:r.__setitem__(1,r[0]))
 def test_early_arm(self):self.check(lambda r:r[0].update(enabled=1))
 def test_fault_enabled(self):self.check(lambda r:r[16].update(enabled=1))
 def test_wrong_generation(self):self.check(lambda r:r[16].update(generation=1))
 def test_restart_budget(self):self.check(lambda r:r[80].update(restarts=9))
 def test_timestamp(self):self.check(lambda r:r[0].update(decision_us=0))
 def test_backend(self):self.check(lambda r:r[0].update(backend='qnx-msgsend'))
 def test_injected(self):self.check(lambda r:r[16].update(injected='normal'))
 def test_wrong_deadline(self):self.check(lambda r:r[0].update(deadline_us=5000))
 def test_late_ok(self):self.check(lambda r:r[0].update(latency_us=40001))
 def test_lockout_io(self):self.check(lambda r:r[81].update(latency_us=1))
 def test_boolean(self):self.check(lambda r:r[0].update(enabled=False))
 def test_budget_failure_retained(self):
  r=copy.deepcopy(self.rows);cfg=dict(self.cfg,overshoot_us=0);idx=next(i for i,x in enumerate(r) if x['result']=='timeout');x=r[idx]
  # Deliberately create a timing-budget violation without breaking monotonic order.
  delta=max(1,40001-x['latency_us']);x['latency_us']+=delta
  for k in ('ipc_end_us','decision_us','end_us'):x[k]+=delta
  for row in r[idx+1:]:
   if (row['trial'],row['scenario'])!=(x['trial'],x['scenario']):break
   for k in ('begin_us','ipc_end_us','decision_us','end_us'):row[k]+=delta
  result=audit(r,cfg,self.cases,'posix-socketpair');self.assertEqual(result['result'],'FAIL');self.assertTrue(any(f['kind']=='timeout_overshoot' for f in result['failures']))
 def test_invalid_contracts(self):
  good=(ROOT/'configs/balanced.srt').read_text(); bad=[good.replace('40 3 2','0 3 2'),good.replace('40 3 2','40 0 2'),good.replace('40 3 2','40 3 9'),good.replace('160 15000','40 15000'),good.replace('normal:0','unknown:0',1),good.replace('normal:0','normal:2',1),good+'\nscenario normal normal:0\n',good.replace('contract balanced','contract invalid"name'),good.replace('40 3 2','40 +3 2'),good.replace('500000 10','500000 101'), 'contract empty 40 3 2 160 15000 10000 500000 10\n']
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'bad.srt'
   for b in bad:
    p.write_text(b)
    with self.subTest(case=b[:100]):
     with self.assertRaises(ValueError):parse(p)
     proc=subprocess.run([str(ROOT/'build/sentinel-host'),'--contract',str(p)],capture_output=True); self.assertEqual(proc.returncode,2);self.assertEqual(proc.stdout,b'')
if __name__=='__main__':unittest.main(verbosity=2)

import copy,json,pathlib,unittest
from policy_audit import audit_matrix,load,select,GRID
class PolicyAudit(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  p=pathlib.Path(__file__).resolve().parents[1]/'evidence/policy-host-v05'
  cls.rows=load(p/'workers-0/policy.jsonl');cls.levels={n:audit_matrix(load(p/f'workers-{n}/policy.jsonl'),'posix-socketpair') for n in (0,4)}
 def test_matrix(self): self.assertEqual(sum(x['passed'] for x in self.levels[0]),540)
 def test_missing(self):
  with self.assertRaises(ValueError):audit_matrix(self.rows[:-1],'posix-socketpair')
 def test_policy_identity(self):
  a=copy.deepcopy(self.rows);a[0]['restart_budget']=2
  with self.assertRaises(ValueError):audit_matrix(a,'posix-socketpair')
 def test_early_arm(self):
  a=copy.deepcopy(self.rows);a[0]['enabled']=1
  with self.assertRaises(ValueError):audit_matrix(a,'posix-socketpair')
 def test_no_candidate(self):self.assertIsNone(select(self.levels,min_healthy=5)['recommended'])
 def test_tight_timing(self):self.assertIsNone(select(self.levels,max_lifecycle_ms=0)['recommended'])
 def test_no_restart(self):self.assertTrue(all(x['budget']==0 for x in select(self.levels,max_budget=0)['candidates'] if x['eligible']))
 def test_failed_policy(self):
  levels=copy.deepcopy(self.levels);levels[4][5]['result']='FAIL'
  self.assertFalse(select(levels)['candidates'][5]['eligible'])
 def test_pareto(self):
  s=select(self.levels);self.assertTrue(s['recommended'] in s['pareto'] or s['recommended'] is None)
if __name__=='__main__':unittest.main(verbosity=2)

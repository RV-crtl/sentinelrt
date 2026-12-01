import copy, pathlib, unittest
from audit import audit,load
class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=load(pathlib.Path(__file__).resolve().parents[1]/'evidence/host.jsonl')
    def check_mutation(self, f):
        rows=copy.deepcopy(self.rows);f(rows)
        with self.assertRaises(ValueError):audit(rows,'posix-socketpair',10)
    def test_baseline(self):self.assertEqual(audit(self.rows,'posix-socketpair',10)['result'],'PASS')
    def test_missing(self):self.check_mutation(lambda r:r.pop())
    def test_duplicate(self):self.check_mutation(lambda r:r.__setitem__(4,r[3]))
    def test_enabled_fault(self):self.check_mutation(lambda r:r[16].update(enabled=1))
    def test_early_arm(self):self.check_mutation(lambda r:r[17].update(enabled=1))
    def test_backend(self):self.check_mutation(lambda r:r[0].update(backend='qnx-msgsend'))
    def test_late_reply(self):self.check_mutation(lambda r:r[0].update(latency_us=40001))
    def test_restart_budget(self):self.check_mutation(lambda r:r[80].update(restarts=3))
    def test_bad_result(self):self.check_mutation(lambda r:r[16].update(result='ok'))
    def test_bad_generation(self):self.check_mutation(lambda r:r[16].update(generation=1))
    def test_unlock(self):self.check_mutation(lambda r:r[81].update(locked=0))
if __name__=='__main__':unittest.main(verbosity=2)

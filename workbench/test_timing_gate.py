import unittest
from timing_gate import assess

def bundle(lifecycle=150000,inhibit=30000,result='bad_range'):
    return dict(schema='sentinelrt-workbench-1',verdict='PASS',backend='qnx-msgsend',records={'0':[dict(trial=0,tick=0,sensor_result='ok',controller_result=result,begin_us=0,decision_us=inhibit,end_us=inhibit+lifecycle)]})
class Tests(unittest.TestCase):
    def test_equal(self): self.assertEqual(assess(bundle())['timing_status'],'PASS')
    def test_lifecycle(self): self.assertEqual(assess(bundle(150001))['timing_status'],'REVIEW')
    def test_inhibit(self): self.assertEqual(assess(bundle(inhibit=30001))['timing_status'],'REVIEW')
    def test_empty(self): self.assertEqual(assess(bundle(result='ok'))['timing_status'],'NO_SAMPLES')
    def test_invalid_limits(self):
        for limit in (0,-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError): assess(bundle(),limit)
    def test_review(self):
        b=bundle();b['verdict']='REVIEW'
        with self.assertRaises(ValueError):assess(b)
if __name__=='__main__': unittest.main(verbosity=2)

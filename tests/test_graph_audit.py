import copy, pathlib, unittest
from graph_audit import audit, load
class GraphAudit(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.rows=load(pathlib.Path(__file__).resolve().parent.parent/'evidence/graph-regression-host.jsonl')
 def verify(self,rows):return audit(rows,'regression','posix-socketpair')
 def test_valid(self):self.assertEqual(self.verify(self.rows)['result'],'PASS')
 def test_missing(self):
  with self.assertRaises(ValueError):self.verify(self.rows[:-1])
 def test_mutations(self):
  for index,key,value in [(0,'enabled',1),(0,'controller_value',42),(0,'sensor_generation',2),(0,'decision_us',-1),(0,'backend','qnx-msgsend'),(11,'controller_result','ok'),(11,'enabled',1),(11,'restarted',1),(11,'sensor_value',42),(11,'sensor_us',0),(0,'sensor_fault','stall')]:
   with self.subTest(key=key,index=index):
    r=copy.deepcopy(self.rows);r[index][key]=value
    # Zero latency on timeout is a failed observation rather than malformed evidence.
    if key=='sensor_us':self.assertEqual(self.verify(r)['result'],'FAIL')
    else:
     with self.assertRaises(ValueError):self.verify(r)
if __name__=='__main__':unittest.main(verbosity=2)

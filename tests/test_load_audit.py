import copy,unittest
from load_audit import verify_meta
class LoadAudit(unittest.TestCase):
 def setUp(self):
  self.m={'schema':1,'suite':'boundary','requested_workers':1,'ready_workers':1,'limit_seconds':120,'graph_exit':0,'expired':0,'interrupted':0,'graph_wall_us':1000000,'workers':[{'id':0,'valid':1,'wall_us':1010000,'cpu_us':900000,'iterations':8192,'checksum':1,'expired':0}],'result':'PASS'}
 def test_good(self):self.assertAlmostEqual(verify_meta(self.m,1,'boundary')['worker_cpu_to_graph_wall_ratio'],.9)
 def test_bad(self):
  for path,value in [('ready_workers',0),('graph_exit',1),('expired',1),('worker.cpu_us',0),('worker.wall_us',1),('worker.iterations',0),('worker.expired',1),('worker.valid',0),('worker.cpu_us',9999999),('result','FAIL')]:
   with self.subTest(path=path):
    m=copy.deepcopy(self.m)
    if path.startswith('worker.'):m['workers'][0][path.split('.')[1]]=value
    else:m[path]=value
    with self.assertRaises(ValueError):verify_meta(m,1,'boundary')
if __name__=='__main__':unittest.main(verbosity=2)

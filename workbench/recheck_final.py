"""Re-audit the published final QNX trace bundle; raw binary comparison is local only."""
import gzip,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests'))
from integration_audit import audit,plan
from contract_audit import require
from timing_gate import assess
b=json.loads(gzip.decompress((ROOT/'workbench/native-final.json.gz').read_bytes()))
p=ROOT/'configs/workbench-demo.srt6';require(b['plan']==p.read_text(encoding='ascii'),'final plan mismatch')
for n in ('0','4'):
    actual=audit(b['records'][n],plan(p),'qnx-msgsend');require(json.loads(json.dumps(actual))==b['summary']['levels'][n]['audit'],'summary mismatch');require(actual['result']=='PASS' and actual['defect_hits']==actual['defect_cases'],'policy audit failed');print(f'{n} workers: {actual["runs"]} runs, {actual["ticks"]} ticks rechecked')
r=assess(b);require(r['timing_status']=='REVIEW' and r['levels'][1]['max_lifecycle_us']==153054,'expected observed timing review missing');print('Final trace replay PASS; timing REVIEW retained. No signed attestation.')

"""Recheck published v0.6 traces (no target executables needed)."""
import gzip,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests'))
from integration_audit import audit,plan
from contract_audit import require
b=json.loads(gzip.decompress((ROOT/'workbench/native-baseline.json.gz').read_bytes()))
p=ROOT/'configs/scenarios.srt6';require(b['plan']==p.read_text(encoding='ascii'),'baseline plan mismatch')
for n in ('0','4'):
    actual=audit(b['records'][n],plan(p),'qnx-msgsend');require(json.loads(json.dumps(actual))==b['summary']['levels'][n]['audit'],'summary mismatch');require(actual['result']=='PASS' and actual['defect_hits']==actual['defect_cases'],'audit failed');print(f'{n} workers: {actual["runs"]} runs, {actual["ticks"]} ticks rechecked')
print('Public trace replay PASS; binary provenance and original byte hashes require local evidence archive.')

#!/usr/bin/env python3
"""Bind returned native binaries and exact scenario plan to the Windows build."""
import hashlib,json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[1];p=root/'evidence/qnx-integration-v06';sys.path.insert(0,str(root/'tests'))
from integration_audit import evaluate
from contract_audit import require

def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
try:
 require((p/'qnx-uname.txt').read_text().split()[0]=='QNX','Not QNX evidence')
 for f in ('sentinel-integration-qnx','sentinel-service'):require(sha(p/f)==sha(root/'build'/f),f+' binary mismatch')
 require(sha(p/'sentinel-load-qnx')=='5fbadcd4e862c1ea77389aaf2eddfcbbff5946323a1f3c802e467419e3776e04','Load wrapper mismatch')
 require(sha(p/'scenarios.srt6')==sha(root/'configs/scenarios.srt6'),'Scenario plan differs')
 s=evaluate(p,'qnx-msgsend');(p/'integration-summary.json').write_text(json.dumps(s,indent=2)+'\n')
 files=[root/'src/integration.c',root/'src/service.c',root/'src/service.h',root/'examples/thermal.c',root/'tests/integration_audit.py',root/'configs/scenarios.srt6',root/'build/sentinel-integration-qnx',root/'build/sentinel-service',root/'evidence/qnx-build-v06.txt',root/'evidence/qcc-variants-v06.txt']+[f for f in p.rglob('*') if f.is_file() and f.name!='sha256.json']
 (p/'sha256.json').write_text(json.dumps({f.relative_to(root).as_posix():sha(f) for f in files},indent=2)+'\n')
 for n,x in s['levels'].items():
  a=x['audit'];print(f'{n} workers: {a["result"]} {a["runs"]} runs; {a["ticks"]} ticks; {a["defect_hits"]}/{a["defect_cases"]} seeded defects observed');print('Policy results:',json.dumps(a['policies']))
 sys.exit(int(any(x['audit']['result']!='PASS' or x['audit']['defect_hits']!=x['audit']['defect_cases'] for x in s['levels'].values())))
except (OSError,ValueError,TypeError,KeyError,IndexError) as e:sys.exit(f'Native integration gate failed: {e}')

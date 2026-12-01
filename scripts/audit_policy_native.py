#!/usr/bin/env python3
import hashlib,json,pathlib,sys,subprocess
root=pathlib.Path(__file__).resolve().parents[1];p=root/'evidence/qnx-policy-v05'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
try:
 if (p/'qnx-uname.txt').read_text().split()[0]!='QNX':raise ValueError('Not QNX evidence')
 if sha(p/'sentinel-policy-qnx')!=sha(root/'build/sentinel-policy-qnx'):raise ValueError('Policy binary mismatch')
 if sha(p/'sentinel-load-qnx')!='5fbadcd4e862c1ea77389aaf2eddfcbbff5946323a1f3c802e467419e3776e04':raise ValueError('Load wrapper differs from verified v0.4 binary')
 rc=subprocess.call([sys.executable,str(root/'tests/policy_audit.py'),str(p),'--backend','qnx-msgsend',*sys.argv[1:]])
 files=[root/'src/policy.c',root/'src/load.c',root/'build/sentinel-policy-qnx',root/'evidence/qnx-build-v05.txt',root/'evidence/qcc-variants-v05.txt']+[f for f in p.rglob('*') if f.is_file() and f.name!='sha256.json']
 (p/'sha256.json').write_text(json.dumps({f.relative_to(root).as_posix():sha(f) for f in files},indent=2)+'\n')
 sys.exit(rc)
except (OSError,ValueError,IndexError) as e:sys.exit(f'Native policy gate failed: {e}')

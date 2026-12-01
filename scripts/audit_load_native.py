#!/usr/bin/env python3
import hashlib,json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests'));from load_audit import audit_level
p=root/'evidence/qnx-load-v04'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
try:
 if (p/'qnx-uname.txt').read_text().split()[0]!='QNX':raise ValueError('Not QNX evidence')
 if sha(p/'sentinel-load-qnx')!=sha(root/'build/sentinel-load-qnx'):raise ValueError('Load executable mismatch')
 if sha(p/'sentinel-graph-qnx')!='5de0dedacb26ffe27488c6b8e76367fc6f2c7b2a2a2d1b05de59bd12a9f113c9':raise ValueError('Graph executable differs from verified v0.3 baseline')
 results={};errors=[]
 for n in (0,2,4):
  try:
   r=audit_level(p/f'workers-{n}',n,'qnx-msgsend');results[str(n)]=r
   for suite,v in r.items():
    s=v['audit'];m=v['load'];print(f'workers={n} {suite}: {s["result"]} {s["passed"]}/{s["runs"]}, {s["records"]} ticks; measured worker CPU/graph wall {m["worker_cpu_to_graph_wall_ratio"]:.3f}')
  except (ValueError,TypeError,KeyError,IndexError,OSError) as e:errors.append(f'workers={n}: {e}');print(errors[-1],file=sys.stderr)
 (p/'load-summary.json').write_text(json.dumps({'results':results,'errors':errors},indent=2)+'\n')
 files=[root/'src/load.c',root/'src/graph.c',root/'build/sentinel-load-qnx',root/'evidence/qnx-build-v04.txt',root/'evidence/qcc-variants-v04.txt']+[f for f in p.rglob('*') if f.is_file() and f.name!='sha256.json']
 (p/'sha256.json').write_text(json.dumps({f.relative_to(root).as_posix():sha(f) for f in files},indent=2)+'\n')
 sys.exit(int(bool(errors) or any(v['audit']['result']!='PASS' for r in results.values() for v in r.values())))
except (ValueError,TypeError,KeyError,IndexError,OSError) as e:sys.exit(f'Native load gate failed: {e}')

import hashlib,json,pathlib,sys
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'tests'))
from graph_audit import audit,load
from graph_report import render
p=root/'evidence/qnx-run-v03'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
try:
 if (p/'qnx-uname.txt').read_text().split()[0]!='QNX':raise ValueError('Not QNX evidence')
 if sha(p/'sentinel-graph-qnx')!=sha(root/'build/sentinel-graph-qnx'):raise ValueError('Executable mismatch')
 summaries=[]
 for suite in ('regression','boundary'):
  if (p/f'{suite}-exit.txt').read_text().strip()!='0':raise ValueError(f'{suite}: nonzero exit; retain logs')
  s=audit(load(p/f'{suite}.jsonl'),suite,'qnx-msgsend');summaries.append(s)
  (p/f'{suite}-summary.json').write_text(json.dumps(s,indent=2)+'\n');print(f'{suite}: {s["result"]} {s["passed"]}/{s["runs"]}, {s["records"]} ticks, {s["downstream_suppressed_ticks"]} downstream suppressions')
 render(summaries,p/'graph-report.html')
 files=[root/'src/graph.c',root/'build/sentinel-graph-qnx',root/'evidence/qnx-build-v03.txt',root/'evidence/qcc-variants-v03.txt']+[f for f in p.iterdir() if f.is_file() and f.name!='sha256.json']
 (p/'sha256.json').write_text(json.dumps({f.relative_to(root).as_posix():sha(f) for f in files},indent=2)+'\n')
except (ValueError,TypeError,KeyError,IndexError,OSError) as e:sys.exit(f'Native gate failed: {e}')
sys.exit(int(any(s['result']!='PASS' for s in summaries)))

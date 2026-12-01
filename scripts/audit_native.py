"""Audit native v0.2 records against the original transferred contracts and executable."""
import pathlib,hashlib,json,sys
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'tests'))
from contract_audit import audit,parse,load
from contract_report import render
p=root/'evidence/qnx-run-v02'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
try:
 if (p/'qnx-uname.txt').read_text().split()[0]!='QNX':raise ValueError('Missing QNX OS identification')
 if sha(p/'sentinel-qnx-v02')!=sha(root/'build/sentinel-qnx-v02'):raise ValueError('Returned executable differs from host build')
 summaries=[];traces=[]
 for n in ('balanced','fast','strict'):
  if (p/f'{n}-exit.txt').read_text().strip()!='0':raise ValueError(f'{n}: nonzero target exit; retain logs')
  if sha(p/f'{n}.srt')!=sha(root/f'configs/{n}.srt'):raise ValueError(f'{n}: contract mismatch')
  rows=load(p/f'{n}.jsonl');s=audit(rows,*parse(root/f'configs/{n}.srt'),'qnx-msgsend');summaries.append(s);traces.append(rows)
  (p/f'{n}-summary.json').write_text(json.dumps(s,indent=2)+'\n');print(f'{n}: {s["result"]} {s["passed_runs"]}/{s["scenario_runs"]}, {s["records"]} records')
 render(summaries,traces,p/'qnx-report.html')
 files=[root/'src/sentinel.c',root/'build/sentinel-qnx-v02',root/'evidence/qcc-variants-v02.txt',root/'evidence/qnx-build-v02.txt']+[f for f in p.iterdir() if f.is_file() and f.name!='sha256.json']
 (p/'sha256.json').write_text(json.dumps({f.relative_to(root).as_posix():sha(f) for f in files},indent=2)+'\n')
except (ValueError,TypeError,KeyError,IndexError,OSError) as e:sys.exit(f'Native gate failed: {e}')
print('Report:',p/'qnx-report.html');sys.exit(int(any(s['result']!='PASS' for s in summaries)))

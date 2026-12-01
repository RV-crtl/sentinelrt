#!/usr/bin/env python3
"""Verify a custom QNX/host run and produce a portable Studio evidence bundle."""
import argparse, hashlib, json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from integration_audit import evaluate, plan, load
from contract_audit import require

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def bundle(folder, expected, reference, backend):
    folder,expected,reference=map(pathlib.Path,(folder,expected,reference))
    require(expected.stat().st_size<=200000,'plan too large')
    cases=plan(expected)
    require(digest(folder/'scenarios.srt6')==digest(expected),'returned plan differs from requested plan')
    names=('sentinel-integration-qnx','sentinel-service','sentinel-load-qnx') if backend=='qnx-msgsend' else ('integration-host','sentinel-service','load-host')
    if backend=='qnx-msgsend': require((folder/'qnx-uname.txt').read_text().split()[0]=='QNX','missing QNX identity')
    hashes={}
    for name in names:
        h=digest(folder/name);require(h==digest(reference/name),name+' differs from reference');hashes[name]=h
    for n in (0,4):
        d=folder/f'workers-{n}'
        require((d/'integration.jsonl').stat().st_size<=2000000,'trace exceeds supported size')
        require((d/'integration-stderr.txt').stat().st_size<=65536,'stderr too large')
    summary=evaluate(folder,backend)
    records={str(n):load(folder/f'workers-{n}/integration.jsonl') for n in (0,4)}
    hashes['scenarios.srt6']=digest(expected)
    for n in (0,4):
        for name in ('integration.jsonl','integration-load.json','integration-exit.txt','integration-stderr.txt'):
            rel=f'workers-{n}/{name}';hashes[rel]=digest(folder/rel)
    stderr={str(n):(folder/f'workers-{n}/integration-stderr.txt').read_text(errors='replace') for n in (0,4)}
    passed=all(x['audit']['result']=='PASS' and x['audit']['defect_hits']==x['audit']['defect_cases'] for x in summary['levels'].values()) and not any(stderr.values())
    return dict(schema='sentinelrt-workbench-1',backend=backend,verdict='PASS' if passed else 'REVIEW',summary=summary,plan=expected.read_text(encoding='ascii'),records=records,sha256=hashes,stderr=stderr,scope='Offline audit of two-service demo with fixed 20 ms per-service deadline, eight ticks, simulated command permission. Matching hashes are not signed attestation.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=pathlib.Path);p.add_argument('--plan',required=True,type=pathlib.Path);p.add_argument('--reference',type=pathlib.Path,default=ROOT/'evidence/qnx-integration-v06');p.add_argument('--backend',choices=['qnx-msgsend','posix-socketpair'],default='qnx-msgsend');p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
    try:
        result=bundle(a.folder,a.plan,a.reference,a.backend);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n',encoding='utf-8');print(result['verdict'],sum(x['audit']['runs'] for x in result['summary']['levels'].values()),'runs;',sum(len(x) for x in result['records'].values()),'ticks; bundle:',a.out);return 0 if result['verdict']=='PASS' else 1
    except (ValueError,OSError,KeyError,TypeError,IndexError) as e: print('Audit rejected:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())

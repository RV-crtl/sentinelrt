#!/usr/bin/env python3
"""Policy-grid oracle and constrained empirical selection. No extrapolation."""
import argparse,csv,json,pathlib,sys
from graph_audit import audit,load,require,CASES
from load_audit import verify_meta
GRID=[(h,b) for h in (2,3,4) for b in (0,1,2)]
N=10*len(CASES)*8

def audit_matrix(rows,backend):
    require(len(rows)==len(GRID)*N,'wrong policy matrix length')
    output=[]
    for k,(h,b) in enumerate(GRID):
        block=rows[k*N:(k+1)*N]; normalized=[]
        for r in block:
            require(type(r.get('healthy_required')) is int and type(r.get('restart_budget')) is int and (r['healthy_required'],r['restart_budget'],r.get('schema'),r.get('suite'))==(h,b,5,'policy'),'policy identity')
            q={k:v for k,v in r.items() if k not in ('healthy_required','restart_budget')};q.update(schema=3,suite='regression');normalized.append(q)
        a=audit(normalized,'regression',backend,healthy=h,budget=b)
        output.append(dict(healthy=h,budget=b,passed=a['passed'],runs=a['runs'],ticks=a['records'],result=a['result'],failures=a['failures'],enabled_ticks=sum(r['enabled'] for r in block),locked_ticks=a['locked_ticks'],lockout_runs=sum(r['locked'] for r in block[7::8]),restarts=sum(r['restarted']>=0 for r in block),suppressed_ticks=a['downstream_suppressed_ticks'],lifecycle_max_us=a['timing'].get('lifecycle_us',{}).get('max') or 0,inhibit_max_us=a['timing'].get('fault_to_inhibit_us',{}).get('max') or 0,by_scenario={n:sum(r['enabled'] for r in block if r['scenario']==n) for n in CASES}))
    return output

def select(levels,min_healthy=3,max_budget=2,max_lifecycle_ms=150,max_inhibit_ms=30):
    require(set(levels)=={0,4},'both measured load conditions required')
    require(all(len(v)==len(GRID) for v in levels.values()),'incomplete policy matrix')
    require(all(type(x) is int and x>=0 for x in (min_healthy,max_budget,max_lifecycle_ms,max_inhibit_ms)),'invalid selection limits')
    result=[]
    for i,(h,b) in enumerate(GRID):
        samples=[levels[n][i] for n in sorted(levels)]
        require(all((s['healthy'],s['budget'])==(h,b) for s in samples),'selection policy order')
        worst=min(s['enabled_ticks']/s['ticks'] for s in samples);restarts=max(s['restarts'] for s in samples)
        lifecycle=max(s['lifecycle_max_us'] for s in samples);inhibit=max(s['inhibit_max_us'] for s in samples)
        why=[]
        if any(s['result']!='PASS' for s in samples):why.append('scenario audit failure')
        if h<min_healthy:why.append('healthy streak below minimum')
        if b>max_budget:why.append('restart budget above maximum')
        if lifecycle>max_lifecycle_ms*1000:why.append('observed lifecycle limit exceeded')
        if inhibit>max_inhibit_ms*1000:why.append('observed inhibition limit exceeded')
        result.append(dict(healthy=h,budget=b,enabled_fraction_worst=worst,restarts_worst=restarts,lifecycle_max_us=lifecycle,inhibit_max_us=inhibit,eligible=not why,exclusions=why))
    eligible=[r for r in result if r['eligible']]
    pareto=[r for r in eligible if not any(q['enabled_fraction_worst']>=r['enabled_fraction_worst'] and q['restarts_worst']<=r['restarts_worst'] and (q['enabled_fraction_worst']>r['enabled_fraction_worst'] or q['restarts_worst']<r['restarts_worst']) for q in eligible)]
    chosen=min(eligible,key=lambda r:(-r['enabled_fraction_worst'],r['restarts_worst'],r['budget'],-r['healthy'])) if eligible else None
    return dict(limits=dict(min_healthy=min_healthy,max_budget=max_budget,max_lifecycle_ms=max_lifecycle_ms,max_inhibit_ms=max_inhibit_ms),candidates=result,pareto=pareto,recommended=chosen,scope='Observed fixed synthetic scenario tick fraction, not time availability, certification or untested-workload guarantee. Limits are user-selected engineering assumptions; independent confirmation required.')

def evaluate(root,backend,**limits):
    root=pathlib.Path(root);levels={};meta={}
    for n in (0,4):
        d=root/f'workers-{n}'
        require((d/'policy-exit.txt').read_text().strip()=='0','runner nonzero')
        meta[n]=verify_meta(json.loads((d/'policy-load.json').read_text()),n,'regression')
        levels[n]=audit_matrix(load(d/'policy.jsonl'),backend)
    return dict(backend=backend,levels=levels,load=meta,selection=select(levels,**limits))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=pathlib.Path);p.add_argument('--backend',required=True,choices=['qnx-msgsend','posix-socketpair']);p.add_argument('--min-healthy',type=int,default=3);p.add_argument('--max-budget',type=int,default=2);p.add_argument('--max-lifecycle-ms',type=int,default=150);p.add_argument('--max-inhibit-ms',type=int,default=30);a=p.parse_args()
    try:s=evaluate(a.root,a.backend,min_healthy=a.min_healthy,max_budget=a.max_budget,max_lifecycle_ms=a.max_lifecycle_ms,max_inhibit_ms=a.max_inhibit_ms)
    except (ValueError,TypeError,KeyError,OSError) as e:sys.exit(f'INVALID: {e}')
    (a.root/'policy-summary.json').write_text(json.dumps(s,indent=2)+'\n');rows=s['selection']['candidates'];
    with (a.root/'policy-tradeoffs.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for n,ps in s['levels'].items():print(f'{n} workers: {sum(x["passed"] for x in ps)}/{sum(x["runs"] for x in ps)} scenarios; {sum(x["ticks"] for x in ps)} ticks')
    print('Recommended:',json.dumps(s['selection']['recommended']))
    return int(any(x['result']!='PASS' for ps in s['levels'].values() for x in ps))
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Independent state-machine replay of user-supplied, bounded external-service plans."""
import argparse, hashlib, json, pathlib, sys, collections
from graph_audit import TEXT, INT, stats
from contract_audit import require, load
from load_audit import verify_meta
FAULTS=('normal','stall','crash','stale','range','generation')
EXPECTED=('ok','timeout','ipc_error','bad_seq','bad_range','bad_generation')

def plan(path):
    rows=[]
    for n,line in enumerate(path.read_text().splitlines()):
        tokens=line.split();require(len(tokens)==28 and all(x.isascii() and x.isdecimal() for x in tokens),'plan format')
        a=list(map(int,tokens));require(a[:2]==[n,3] and a[2] in (1,2) and a[3] in (0,1),'plan identity')
        steps=[a[k:k+3] for k in range(4,28,3)];require(all(s in range(6) and c in range(6) and r in (0,1) for s,c,r in steps),'plan step')
        rows.append((n,a[2],a[3],steps))
    require(0<len(rows)<=160,'plan size');return rows

def audit(rows, cases, backend):
    require(len(rows)==8*len(cases),'record count');metrics={b:collections.Counter() for b in (1,2)};timing={b:collections.defaultdict(list) for b in (1,2)};defect_hits=0;defect_cases=0;unexpected=[];defect_evidence=[]
    for n,b,defect,steps in cases:
        gen=[1,1];locked=enabled=streak=previous=0;m=metrics[b];m['runs']+=1;defect_cases+=defect
        for i,(sf,cf,arm) in enumerate(steps):
            r=rows[n*8+i];loc=f'run {n} tick {i}'
            def ck(ok,msg):require(ok,loc+': '+msg)
            ck(set(r)==TEXT|INT|{'healthy_required','restart_budget'} and all(type(r[k]) is int for k in INT|{'healthy_required','restart_budget'}) and all(type(r[k]) is str for k in TEXT),'schema')
            ck((r['schema'],r['backend'],r['suite'],r['scenario'],r['trial'],r['tick'],r['deadline_us'],r['delay_ms'],r['sensor_fault'],r['controller_fault'],r['arm'],r['healthy_required'],r['restart_budget'])==(6,backend,'integration','demo_defect' if defect else 'generated',n,i,20000,80,FAULTS[sf],FAULTS[cf],arm,3,b),'identity')
            ck(previous<=r['begin_us']<=r['ipc_end_us']<=r['decision_us']<=r['end_us'],'time order');previous=r['end_us'];bad=-1;restart=-1
            rs=[r['sensor_result'],r['controller_result']];lat=[r['sensor_us'],r['controller_us']];val=[r['sensor_value'],r['controller_value']]
            ck(min(lat)>=0 and sum(lat)<=r['ipc_end_us']-r['begin_us'],'IPC intervals')
            for j,f in enumerate((sf,cf)):
                res=rs[j];expected=EXPECTED[f]
                if locked or bad>=0:
                    ck(res=='skipped' and lat[j]==0 and val[j]==-1,'downstream/lockout suppression');m['suppressed']+=int(j==1 and not locked);continue
                if j==1 and defect and i==3 and f==0:expected='bad_range'
                ck(res in EXPECTED,'unknown result')
                # Deadline misses can preempt any response, even an injected invalid reply.
                if res!=expected:
                    if res=='timeout':m['unexpected_timeouts']+=1
                    else:unexpected.append(dict(run=n,tick=i,role=j,expected=expected,observed=res))
                if res=='ok':ck(lat[j]<=20000 and val[j]==(42 if j==0 else 84),'late or invalid accepted value')
                else:ck(val[j]==-1,'failed value exposed');bad=j
                if res=='timeout':ck(lat[j]>=15000,'early timeout');timing[b]['timeout_overshoot_us'].append(max(0,lat[j]-20000))
                if j==1 and defect and i==3 and f==0 and res=='bad_range':defect_hits+=1;defect_evidence.append(dict(run=n,tick=i,budget=b,controller_fault=r['controller_fault'],result=res))
            if locked or bad>=0:enabled=streak=0
            else:streak=min(3,streak+1);enabled=int(bool(enabled or (arm and streak==3)))
            if bad>=0:
                timing[b]['inhibit_us'].append(r['decision_us']-r['begin_us']);timing[b]['lifecycle_us'].append(r['end_us']-r['decision_us'])
                if gen[bad]<=b:gen[bad]+=1;restart=bad;m['restarts']+=1
                else:locked=1
            ck((r['enabled'],r['streak'],r['locked'],r['sensor_generation'],r['controller_generation'],r['restarted'])==(enabled,streak,locked,*gen,restart),'policy state mismatch')
            m['ticks']+=1;m['enabled']+=enabled;m['locked']+=locked
    return dict(result='PASS' if not unexpected else 'FAIL',runs=len(cases),ticks=len(rows),defect_cases=defect_cases,defect_hits=defect_hits,defect_evidence=defect_evidence,unexpected=unexpected,policies={b:dict(m,enabled_fraction=m['enabled']/m['ticks'] if m['ticks'] else None,timing={k:stats(v) for k,v in timing[b].items()}) for b,m in metrics.items()})

def evaluate(root,backend):
    p=pathlib.Path(root);cases=plan(p/'scenarios.srt6');levels={}
    for n in (0,4):
        d=p/f'workers-{n}';require((d/'integration-exit.txt').read_text().strip()=='0','nonzero execution');meta=verify_meta(json.loads((d/'integration-load.json').read_text()),n,'regression');levels[n]=dict(audit=audit(load(d/'integration.jsonl'),cases,backend),load=meta)
    return dict(backend=backend,plan_sha256=hashlib.sha256((p/'scenarios.srt6').read_bytes()).hexdigest(),levels=levels,scope='Observed eight-tick synthetic paired scenarios; not time availability or safety certification. Timeout preemption counted separately. Application defect intentionally seeded.')

def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('--backend',required=True,choices=['qnx-msgsend','posix-socketpair']);a=p.parse_args()
    try:s=evaluate(a.root,a.backend)
    except (ValueError,TypeError,KeyError,OSError) as e:sys.exit(f'INVALID: {e}')
    (a.root/'integration-summary.json').write_text(json.dumps(s,indent=2)+'\n')
    for n,x in s['levels'].items():
        v=x['audit'];print(f'{n} workers: {v["result"]} {v["runs"]} runs; {v["ticks"]} ticks; {v["defect_hits"]}/{v["defect_cases"]} application defects observed');print(v['policies'])
    return int(any(x['audit']['result']!='PASS' for x in s['levels'].values()))
if __name__=='__main__':sys.exit(main())

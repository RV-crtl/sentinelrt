#!/usr/bin/env python3
"""Independent scenario oracle. A passing log is evidence, not a trusted signature."""
import argparse, collections, json, pathlib, statistics
SCENARIOS = ('normal','stall','crash','stale','range','generation','restart_storm')
FAULT_RESULTS = {'stall':'timeout','crash':'ipc_error','stale':'bad_seq','range':'bad_range','generation':'bad_generation'}
FIELDS = {'backend','scenario','trial','step','injected','result','latency_us','deadline_us','arm_request','healthy_streak','enabled','generation','restarted','restarts','locked'}
def check(condition, message):
    if not condition: raise ValueError(message)
def audit(rows, backend, trials):
    check(len(rows)==trials*7*12,'wrong number of records')
    counts=collections.Counter(); lat=collections.defaultdict(list); results=[]
    idx=0
    for trial in range(trials):
        for scenario in SCENARIOS:
            streak=restart=0; enabled=locked=0
            for step in range(12):
                r=rows[idx]; idx+=1; loc=f'{trial}/{scenario}/{step}'
                check(set(r)==FIELDS,f'{loc}: field mismatch')
                check(r['backend']==backend and r['trial']==trial and r['scenario']==scenario and r['step']==step,f'{loc}: identity/order')
                check(all(type(r[k]) is int for k in FIELDS-{'backend','scenario','injected','result'}),f'{loc}: noninteger field')
                injected = ('stall' if step in (4,6,8) else 'normal') if scenario=='restart_storm' else (scenario if step==4 else 'normal')
                arm=int(step in (3,5,8,11)); was_locked=locked
                expected='locked' if locked else FAULT_RESULTS.get(injected,'ok')
                check(r['injected']==injected and r['result']==expected,f'{loc}: expected {expected}, got {r["result"]}')
                check(r['deadline_us']==40000 and r['latency_us']>=0,f'{loc}: latency/deadline')
                if expected=='ok':check(r['latency_us']<=40000,f'{loc}: accepted late response')
                if expected=='locked':check(r['latency_us']==0,f'{loc}: I/O during lockout')
                if expected=='timeout':check(r['latency_us']>=35000,f'{loc}: timeout unexpectedly early (5 ms tolerance)')
                restarted=0
                if expected=='ok':
                    streak=min(3,streak+1)
                    if arm and streak==3:enabled=1
                else:
                    enabled=0;streak=0
                    if not was_locked:
                        if restart<2:restart+=1;restarted=1
                        else:locked=1
                exp={'arm_request':arm,'healthy_streak':streak,'enabled':enabled,'generation':restart+1,'restarted':restarted,'restarts':restart,'locked':locked}
                check(all(r[k]==v for k,v in exp.items()),f'{loc}: policy mismatch {exp}')
                counts[expected]+=1
                if not was_locked:lat[expected].append(r['latency_us'])
            results.append({'trial':trial,'scenario':scenario,'pass':True,'restarts':restart,'locked':bool(locked),'final_enabled':bool(enabled)})
    return {'result':'PASS','backend':backend,'trials':trials,'scenario_runs':len(results),'records':len(rows),'result_counts':dict(counts),'latency_us':{k:{'n':len(v),'median':statistics.median(v),'max':max(v)} for k,v in lat.items()},'scenario_results':results,'scope':'Measured IPC round-trip time only; not worst-case execution time or physical fail-safe timing.'}
def load(path):return [json.loads(s) for s in pathlib.Path(path).read_text().splitlines() if s.strip()]
def main():
    p=argparse.ArgumentParser();p.add_argument('log');p.add_argument('--expect-backend',required=True,choices=['posix-socketpair','qnx-msgsend']);p.add_argument('--trials',type=int,required=True);p.add_argument('--out',required=True);a=p.parse_args()
    try: summary=audit(load(a.log),a.expect_backend,a.trials)
    except (ValueError,KeyError,TypeError) as e:raise SystemExit(f'FAIL: {e}')
    pathlib.Path(a.out).write_text(json.dumps(summary,indent=2)+'\n');print(f'PASS: {summary["scenario_runs"]} scenarios, {summary["records"]} checked records ({summary["backend"]})')
if __name__=='__main__':main()

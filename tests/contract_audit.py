#!/usr/bin/env python3
"""Independent strict contract interpreter and trace oracle; no runtime dependencies."""
import argparse, collections, json, pathlib, re, statistics, sys
FAULTS={'normal':'ok','stall':'timeout','crash':'ipc_error','stale':'bad_seq','range':'bad_range','generation':'bad_generation'}
PARAMS=('deadline_ms','healthy','restart_limit','stall_ms','overshoot_us','decision_budget_us','lifecycle_budget_us','trials')
BOUNDS=((5,500),(1,32),(0,8),(1,2000),(0,500000),(0,500000),(0,2000000),(1,100))
TEXT={'backend','contract','scenario','injected','result'}
NUM={'schema','trial','step','latency_us','deadline_us','arm_request','healthy_streak','enabled','generation','restarted','restarts','locked','startup_us','begin_us','ipc_end_us','decision_us','end_us'}
def require(cond,msg):
    if not cond: raise ValueError(msg)
def parse(path):
    config=None; cases={}
    raw=pathlib.Path(path).read_bytes(); require(all(v in (9,10,13) or 32<=v<=126 for v in raw),'invalid contract byte')
    for lineno,line in enumerate(raw.decode('ascii').replace('\r\n','\n').split('\n'),1):
        require(len(line)<4095,f'line {lineno}: too long')
        words=line.split()
        if not words or words[0].startswith('#'):continue
        require(len(words)>=3 and re.fullmatch(r'[a-zA-Z0-9_-]{1,31}',words[1]),f'line {lineno}: invalid name')
        if config is None:
            require(words[0]=='contract' and len(words)==10,f'line {lineno}: header')
            require(all(re.fullmatch(r'[0-9]+',v) for v in words[2:]),'nondecimal parameter')
            values=list(map(int,words[2:])); require(all(lo<=n<=hi for n,(lo,hi) in zip(values,BOUNDS)),'parameter outside bounds')
            config=dict(zip(PARAMS,values),name=words[1]); require(config['stall_ms']>config['deadline_ms'],'stall must exceed deadline')
        else:
            require(words[0]=='scenario' and words[1] not in cases and len(cases)<16 and len(words[2:])<=64,'invalid scenario')
            steps=[]
            for token in words[2:]:
                f,sep,a=token.partition(':');require(sep and f in FAULTS and a in ('0','1'),'invalid action');steps.append((f,int(a)))
            cases[words[1]]=steps
    require(config is not None and bool(cases),'missing contract/scenarios'); return config,cases

def load(path):
    def unique(pairs):
        d={}
        for k,v in pairs:require(k not in d,'duplicate JSON key');d[k]=v
        return d
    return [json.loads(line,object_pairs_hook=unique) for line in pathlib.Path(path).read_text().splitlines() if line.strip()]

def audit(rows, config, cases, backend):
    require(backend in ('qnx-msgsend','posix-socketpair'),'invalid backend')
    require(len(rows)==config['trials']*sum(map(len,cases.values())),'wrong record count')
    ix=0; failures=[]; summaries=[]; lat=collections.defaultdict(list); timing=collections.defaultdict(list); counts=collections.Counter()
    for t in range(config['trials']):
        for sc,actions in cases.items():
            streak=rest=enabled=locked=0; prev_end=0; startup=None; prior_fail=len(failures)
            for step,(fault,arm) in enumerate(actions):
                r=rows[ix];ix+=1;loc=f'{config["name"]}/{t}/{sc}/{step}'
                require(isinstance(r,dict) and set(r)==NUM|TEXT,loc+': schema fields')
                require(all(type(r[k]) is int and r[k]>=0 for k in NUM),loc+': numeric fields')
                require(r['schema']==2 and (r['backend'],r['contract'],r['trial'],r['scenario'],r['step'],r['injected'],r['arm_request'])==(backend,config['name'],t,sc,step,fault,arm),loc+': identity or action mismatch')
                require(r['deadline_us']==config['deadline_ms']*1000,loc+': deadline mismatch')
                if startup is None: startup=r['startup_us'];timing['startup_us'].append(startup)
                require(r['startup_us']==startup and startup<=r['begin_us'] and prev_end<=r['begin_us']<=r['ipc_end_us']<=r['decision_us']<=r['end_us'],loc+': nonmonotonic timestamps')
                prev_end=r['end_us']; was_locked=locked; expected='locked' if was_locked else FAULTS[fault];actual=r['result']
                require(actual in set(FAULTS.values())|{'locked'} and (actual=='locked')==bool(was_locked),loc+': invalid result or unexpected lockout')
                if actual!=expected: failures.append({'at':loc,'kind':'scenario','detail':f'expected {expected}; observed {actual}'})
                delay=r['latency_us']; deadline=r['deadline_us'];decision=r['decision_us']-r['ipc_end_us'];lifecycle=r['end_us']-r['decision_us']
                require(delay<=r['ipc_end_us']-r['begin_us'],loc+': IPC outside measured interval')
                if was_locked:require(delay==0,loc+': IPC during lockout')
                else:
                    lat[actual].append(delay);timing['post_ipc_decision_us'].append(decision)
                    if actual=='ok':require(delay<=deadline,loc+': accepted late response')
                    if actual=='timeout':
                        # Runtime may time out early due to clock resolution; a large early timeout is a failed observation.
                        if delay<max(0,deadline-5000):failures.append({'at':loc,'kind':'early_timeout','detail':delay})
                        over=max(0,delay-deadline); timing['timeout_overshoot_us'].append(over)
                        if over>config['overshoot_us']:failures.append({'at':loc,'kind':'timeout_overshoot','detail':over})
                    if decision>config['decision_budget_us']:failures.append({'at':loc,'kind':'decision_budget','detail':decision})
                    if actual!='ok':
                        timing['fault_to_decision_us'].append(r['decision_us']-r['begin_us']);timing['lifecycle_us'].append(lifecycle)
                        if lifecycle>config['lifecycle_budget_us']:failures.append({'at':loc,'kind':'lifecycle_budget','detail':lifecycle})
                restarted=0
                if actual=='ok':
                    streak=min(streak+1,config['healthy']);enabled=int(bool(enabled or (arm and streak>=config['healthy'])))
                else:
                    streak=enabled=0
                    if not was_locked:
                        if rest<config['restart_limit']:rest+=1;restarted=1
                        else:locked=1
                state={'healthy_streak':streak,'enabled':enabled,'generation':rest+1,'restarts':rest,'restarted':restarted,'locked':locked}
                require(all(r[k]==v for k,v in state.items()),loc+': incorrect policy state')
                counts[actual]+=1
            summaries.append({'trial':t,'scenario':sc,'pass':len(failures)==prior_fail,'restarts':rest,'locked':bool(locked),'final_enabled':bool(enabled)})
    def stats(v):return {'n':len(v),'median':statistics.median(v),'p95':sorted(v)[max(0,(95*len(v)+99)//100-1)],'max':max(v)}
    return {'result':'FAIL' if failures else 'PASS','backend':backend,'contract':config,'records':len(rows),'scenario_runs':len(summaries),'passed_runs':sum(s['pass'] for s in summaries),'counts':dict(counts),'latency_us':{k:stats(v) for k,v in lat.items()},'timing_us':{k:stats(v) for k,v in timing.items()},'failures':failures,'scenarios':summaries,'scope':'Observed monotonic clock timing and simulated permission policy; not a certified bound, physical actuation or authenticated measurement.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('contract');p.add_argument('trace');p.add_argument('--backend',required=True,choices=['qnx-msgsend','posix-socketpair']);p.add_argument('--out',required=True);a=p.parse_args()
    try:s=audit(load(a.trace),*parse(a.contract),a.backend)
    except (ValueError,TypeError,KeyError,OSError) as e:sys.exit(f'INVALID EVIDENCE: {e}')
    pathlib.Path(a.out).write_text(json.dumps(s,indent=2)+'\n');print(f'{s["result"]}: {s["passed_runs"]}/{s["scenario_runs"]} scenarios; {s["records"]} records ({s["contract"]["name"]})')
    return int(s['result']!='PASS')
if __name__=='__main__':sys.exit(main())

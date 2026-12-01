#!/usr/bin/env python3
"""Independent oracle for two-service synthetic graph; boundary outcomes observed, not predicted."""
import argparse, collections, json, pathlib, statistics, sys
from contract_audit import load, require
# Independently specified expected scenario contracts, in execution order.
def seq(s,c,a):return list(zip(s.split(),c.split(),map(int,a)))
N='normal'; normals=' '.join([N]*8)
CASES={
 'normal':seq(normals,normals,'11100000'),
 'sensor_stall':seq('normal normal normal stall normal normal normal normal',normals,'00111110'),
 'sensor_crash':seq('normal normal normal crash normal normal normal normal',normals,'00100110'),
 'controller_range':seq(normals,'normal normal normal range normal normal normal normal','00111010'),
 'mixed':seq('normal normal normal stale normal normal normal normal','normal normal normal generation generation normal normal normal','00111111'),
 'lockout':seq(normals,'normal normal normal crash range normal normal normal','00111111')}
RESULT={'normal':'ok','stall':'timeout','crash':'ipc_error','range':'bad_range','stale':'bad_seq','generation':'bad_generation'}
TEXT=set('backend suite scenario sensor_fault controller_fault sensor_result controller_result'.split())
INT=set('schema trial tick deadline_us delay_ms arm sensor_us controller_us sensor_value controller_value enabled streak locked sensor_generation controller_generation restarted begin_us ipc_end_us decision_us end_us'.split())
def expected(suite):
 if suite=='regression':return [(n,t,20,80,c) for t in range(10) for n,c in CASES.items()]
 if suite=='boundary':return [('delay_sweep',t,d,x,CASES['sensor_stall']) for d in (10,20,40) for x in (d//2,d-2,d-1,d,d+1,d+2,d*2) for t in range(10)]
 raise ValueError('Unknown suite')
def stats(a):return {'n':len(a),'median':statistics.median(a),'p95':sorted(a)[(95*len(a)+99)//100-1],'max':max(a)} if a else {'n':0,'median':None,'p95':None,'max':None}
def audit(rows,suite,backend,*,healthy=3,budget=1):
 require(type(healthy) is int and 1<=healthy<=8 and type(budget) is int and 0<=budget<=8,"invalid policy")
 exp=expected(suite);require(len(rows)==len(exp)*8,'wrong record count');fail=[]; runs=0; skips=0; locked_ticks=0; timings=collections.defaultdict(list); cells=collections.defaultdict(list)
 for idx,(name,trial,d,delay,steps) in enumerate(exp):
  streak=enabled=locked=0; gen=[1,1];prev=0;before=len(fail)
  for i,(sf,cf,arm) in enumerate(steps):
   r=rows[idx*8+i];loc=f'{suite}/{d}/{delay}/{trial}/{name}/{i}'
   def check(cond,msg):require(cond,loc+': '+msg)
   def assess(cond,msg):
    if not cond:fail.append({'at':loc,'detail':msg})
   check(set(r)==TEXT|INT and all(type(r[k]) is int for k in INT) and all(type(r[k]) is str for k in TEXT),'schema')
   check((r['schema'],r['backend'],r['suite'],r['scenario'],r['trial'],r['tick'],r['deadline_us'],r['delay_ms'],r['sensor_fault'],r['controller_fault'],r['arm'])==(3,backend,suite,name,trial,i,d*1000,delay,sf,cf,arm),'identity')
   check(prev<=r['begin_us']<=r['ipc_end_us']<=r['decision_us']<=r['end_us'],'time order');prev=r['end_us']
   sl,cl=r['sensor_us'],r['controller_us'];sr,cr=r['sensor_result'],r['controller_result'];sv,cv=r['sensor_value'],r['controller_value']
   check(sl>=0 and cl>=0 and sl+cl<=r['ipc_end_us']-r['begin_us'],'IPC intervals')
   was_locked=locked;bad=-1;restarted=-1
   if was_locked:check(sr==cr=='skipped','IPC after lockout');locked_ticks+=1
   else:
    check(sr in RESULT.values(),'sensor result')
    if suite=='boundary' and sf=='stall':
     assess(sr in ('ok','timeout'),'unexpected delay-sweep result');cells[(d,delay)].append((sr,sl))
    else:assess(sr==RESULT[sf],f'sensor expected {RESULT[sf]}, got {sr}')
    if sr!='ok':bad=0;check(cr=='skipped','downstream invoked after sensor failure');skips+=1
    else:
     check(cr in RESULT.values(),'controller result');assess(cr==RESULT[cf],f'controller expected {RESULT[cf]}, got {cr}')
     if cr!='ok':bad=1
   for res,lat,val,want in ((sr,sl,sv,42),(cr,cl,cv,84)):
    if res=='skipped':check(lat==0 and val==-1,'skipped service has response')
    elif res=='ok':check(lat<=d*1000 and val==want,'invalid or late accepted reply');timings['valid_ipc_us'].append(lat)
    else:check(val==-1,'failed service value exposed')
    if res=='timeout':
     assess(lat>=max(0,d*1000-5000),'early timeout');timings['timeout_overshoot_us'].append(max(0,lat-d*1000))
   if was_locked or bad>=0:streak=enabled=0
   else:streak=min(healthy,streak+1);enabled=int(bool(enabled or (arm and streak>=healthy)))
   if bad>=0:
    timings['fault_to_inhibit_us'].append(r['decision_us']-r['begin_us']);timings['lifecycle_us'].append(r['end_us']-r['decision_us'])
    if gen[bad]<1+budget:gen[bad]+=1;restarted=bad
    else:locked=1
   check((r['enabled'],r['streak'],r['locked'],r['sensor_generation'],r['controller_generation'],r['restarted'])==(enabled,streak,locked,*gen,restarted),'policy state mismatch')
  runs+=len(fail)==before
 return {'suite':suite,'backend':backend,'result':'PASS' if not fail else 'FAIL','runs':len(exp),'passed':runs,'records':len(rows),'downstream_suppressed_ticks':skips,'locked_ticks':locked_ticks,'failures':fail,'timing':{k:stats(v) for k,v in timings.items()},'boundary':[{'deadline_ms':d,'injected_delay_ms':x,'attempts':len(v),'accepted':sum(r=='ok' for r,l in v),'timeouts':sum(r=='timeout' for r,l in v),'ipc_us':stats([l for r,l in v])} for (d,x),v in sorted(cells.items())], 'scope':'Per-service deadlines, not end-to-end deadline; synthetic workers, logical permission; observed boundary is not a schedulability guarantee.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('suite',choices=['regression','boundary']);p.add_argument('trace');p.add_argument('--backend',required=True,choices=['qnx-msgsend','posix-socketpair']);p.add_argument('--out',required=True);a=p.parse_args()
 try:s=audit(load(a.trace),a.suite,a.backend)
 except (ValueError,TypeError,KeyError,OSError) as e:sys.exit(f'INVALID: {e}')
 pathlib.Path(a.out).write_text(json.dumps(s,indent=2)+'\n');print(f'{a.suite}: {s["result"]} {s["passed"]}/{s["runs"]}; {s["records"]} ticks; {s["downstream_suppressed_ticks"]} downstream suppressions');return int(s['result']!='PASS')
if __name__=='__main__':sys.exit(main())

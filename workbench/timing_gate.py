"""Separate empirical timing acceptance from policy correctness; input must be audited first."""
import argparse,json,math,pathlib,sys

def assess(bundle, lifecycle_ms=150.0, inhibit_ms=30.0):
    if not all(math.isfinite(x) and x>0 for x in (lifecycle_ms,inhibit_ms)):
        raise ValueError('Timing limits must be finite positive numbers')
    if bundle['schema']!='sentinelrt-workbench-1' or bundle['verdict']!='PASS':
        raise ValueError('A passing Workbench audit bundle is required')
    levels=[]
    for n,rows in sorted(bundle['records'].items()):
        faults=[r for r in rows if any(r[k] not in ('ok','skipped') for k in ('sensor_result','controller_result'))]
        samples=[(r['trial'],r['tick'],r['end_us']-r['decision_us'],r['decision_us']-r['begin_us']) for r in faults]
        violations=[dict(run=t,tick=i,lifecycle_us=l,inhibit_us=h) for t,i,l,h in samples if l>lifecycle_ms*1000 or h>inhibit_ms*1000]
        levels.append(dict(workers=int(n),fault_samples=len(samples),max_lifecycle_us=max((s[2] for s in samples),default=None),max_inhibit_us=max((s[3] for s in samples),default=None),violations=violations,status='REVIEW' if violations else 'PASS' if samples else 'NO_SAMPLES'))
    return dict(backend=bundle['backend'],policy_audit=bundle['verdict'],timing_status='REVIEW' if any(x['status']=='REVIEW' for x in levels) else 'NO_SAMPLES' if not levels or any(x['status']=='NO_SAMPLES' for x in levels) else 'PASS',limits_ms=dict(lifecycle=lifecycle_ms,inhibit=inhibit_ms),levels=levels,scope='Observed fault-tick intervals only; not WCET, physical inhibition, or signed provenance. Re-run the raw evidence auditor before relying on this report.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('bundle',type=pathlib.Path);p.add_argument('--lifecycle-ms',type=float,default=150);p.add_argument('--inhibit-ms',type=float,default=30);p.add_argument('--out',type=pathlib.Path);a=p.parse_args()
    try:r=assess(json.loads(a.bundle.read_text(encoding='utf-8')),a.lifecycle_ms,a.inhibit_ms);s=json.dumps(r,indent=2,allow_nan=False)+'\n';print(s,end='');a.out.write_text(s,encoding='utf-8') if a.out else None;return 0 if r['timing_status']=='PASS' else 1
    except (ValueError,KeyError,TypeError,OSError) as e:print('Invalid timing input:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())

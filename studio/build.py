#!/usr/bin/env python3
"""Audit graph traces and package a self-contained, offline replay workspace."""
import argparse, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from graph_audit import audit, load
from load_audit import audit_level


def dataset(label, backend, regression, boundary):
    records = {}; summaries = {}; hashes = {}
    for suite, path in [('regression', regression), ('boundary', boundary)]:
        path = pathlib.Path(path)
        rows = load(path)
        summaries[suite] = audit(rows, suite, backend)
        records[suite] = rows
        hashes[suite] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(label=label, backend=backend, records=records, summaries=summaries, hashes=hashes)


def render(datasets, target):
    # Protect the script element even if later schemas permit free-form strings.
    payload = json.dumps(datasets, separators=(',', ':'), allow_nan=False).replace('<', '\\u003c').replace('&', '\\u0026')
    template = (ROOT / 'studio/index.html').read_text(encoding='utf-8')
    assert template.count('/*__DATA__*/[]') == 1
    pathlib.Path(target).write_text(template.replace('/*__DATA__*/[]', payload), encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native', type=pathlib.Path, default=ROOT/'evidence/qnx-run-v03')
    p.add_argument('--host', type=pathlib.Path, default=ROOT/'evidence')
    p.add_argument('--out', type=pathlib.Path, default=ROOT/'studio/SentinelRT_Studio.html')
    p.add_argument('--only', choices=['native', 'host', 'both'], default='both')
    p.add_argument('--load-native', type=pathlib.Path, help='Audited QNX load directory')
    p.add_argument('--load-host', type=pathlib.Path, help='Audited Linux load directory')
    a = p.parse_args(); data = []
    try:
        if a.only != 'host':
            if (a.native/'qnx-uname.txt').read_text().split()[0] != 'QNX': raise ValueError('native OS evidence missing')
            for suite in ('regression','boundary'):
                if (a.native/f'{suite}-exit.txt').read_text().strip() != '0': raise ValueError(f'{suite}: nonzero exit; preserve raw logs')
            data.append(dataset('QNX 8.0 VM · native', 'qnx-msgsend', a.native/'regression.jsonl', a.native/'boundary.jsonl'))
        if a.only != 'native':
            data.append(dataset('Linux · reference', 'posix-socketpair', a.host/'graph-regression-host.jsonl', a.host/'graph-boundary-host.jsonl'))
        for directory, backend, label in [(a.load_native, 'qnx-msgsend', 'QNX 8.0 VM'), (a.load_host, 'posix-socketpair', 'Linux reference')]:
            if directory is None: continue
            if backend == 'qnx-msgsend' and (directory/'qnx-uname.txt').read_text().split()[0] != 'QNX': raise ValueError('load OS evidence missing')
            for n in (0,2,4):
                path=directory/f'workers-{n}'
                verified=audit_level(path,n,backend)
                d=dataset(f'{label} · {n} load workers',backend,path/'regression.jsonl',path/'boundary.jsonl')
                d['load']={s:v['load'] for s,v in verified.items()}
                data.append(d)
        a.out.parent.mkdir(parents=True, exist_ok=True); render(data,a.out)
        for d in data:
            for s in d['summaries'].values(): print(f'{d["label"]}: {s["suite"]} {s["result"]} {s["passed"]}/{s["runs"]}, {s["records"]} ticks')
        print(f'Wrote {a.out}')
        return int(any(s['result'] != 'PASS' for d in data for s in d['summaries'].values()))
    except (OSError, ValueError, TypeError, KeyError, IndexError) as e:
        print(f'Studio build rejected: {e}', file=sys.stderr); return 2
if __name__ == '__main__': sys.exit(main())

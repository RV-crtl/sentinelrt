"""Offline report; no external dependencies or assets."""
import json,html,pathlib,sys
from graph_audit import audit,load

def render(summaries,out):
 e=html.escape
 parts=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SentinelRT | dependency and deadline evidence</title><style>body{font:16px system-ui;background:#111827;color:#e5e7eb;max-width:1000px;margin:40px auto;padding:20px}h1,h2{color:#f8fafc}p{line-height:1.55}table{border-collapse:collapse;width:100%}td,th{padding:9px;text-align:left;border-bottom:1px solid #374151}th{color:#a5b4fc}section{padding:20px;margin:18px 0;background:#1e293b;border-radius:10px} .bar{height:15px;background:#475569;width:100%;border-radius:4px;overflow:hidden}.fill{height:100%;background:#34d399}.muted{color:#b6c2d1}strong{font-size:22px}</style><h1>SentinelRT / v0.3</h1><p>Two-service dependency verification and observed deadline boundary</p>']
 for s in summaries:
  parts.append(f'<section><h2>{e(s["suite"].title())} · {e(s["backend"])}</h2><strong>{s["result"]}: {s["passed"]}/{s["runs"]} runs</strong><p>{s["records"]} ticks · {s["downstream_suppressed_ticks"]} downstream suppressions · {s["locked_ticks"]} locked ticks</p><table><tr><th>Timing (µs)</th><th>N</th><th>Median</th><th>P95</th><th>Max</th></tr>')
  for k,v in s['timing'].items():parts.append(f'<tr><td>{e(k)}</td><td>{v["n"]}</td><td>{v["median"]}</td><td>{v["p95"]}</td><td>{v["max"]}</td></tr>')
  parts.append('</table>')
  if s['boundary']:
   parts.append('<h2>Observed acceptance by injected delay</h2><p class="muted">Green = fraction accepted within deadline. Near-deadline results are observations, not required passes.</p><table><tr><th>Deadline (ms)</th><th>Delay (ms)</th><th>Accepted / attempts</th><th>Acceptance</th><th>Max IPC (µs)</th></tr>')
   for v in s['boundary']:
    parts.append(f'<tr><td>{v["deadline_ms"]}</td><td>{v["injected_delay_ms"]}</td><td>{v["accepted"]}/{v["attempts"]}</td><td><div class="bar"><div class="fill" style="width:{100*v["accepted"]/v["attempts"]}%"></div></div></td><td>{v["ipc_us"]["max"]}</td></tr>')
   parts.append('</table>')
  if s['failures']:parts.append('<pre>'+e(json.dumps(s['failures'],indent=2))+'</pre>')
  parts.append('<p class="muted">'+e(s['scope'])+'</p></section>')
 pathlib.Path(out).write_text(''.join(parts)+'</html>',encoding='utf-8')
if __name__=='__main__':render([json.loads(pathlib.Path(p).read_text()) for p in sys.argv[2:]],sys.argv[1])

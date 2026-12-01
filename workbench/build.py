#!/usr/bin/env python3
"""Build self-contained offline workbench with actual audited reference datasets."""
import json,pathlib,argparse,gzip
ROOT=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=pathlib.Path,default=ROOT/'SentinelRT_Workbench.html');a=p.parse_args()
html=(ROOT/'index.html').read_text(encoding='utf-8')
for tag,name in [('NATIVE','native-baseline.json'),('HOST','host-demo.json'),('FINAL','native-final.json')]:
    source=ROOT/name;data=json.loads(source.read_text() if source.exists() else gzip.decompress(source.with_suffix('.json.gz').read_bytes()));encoded=json.dumps(data,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('&','\\u0026')
    assert html.count('/*__'+tag+'__*/null')==1
    html=html.replace('/*__'+tag+'__*/null',encoded)
a.out.write_text(html,encoding='utf-8');print(a.out)

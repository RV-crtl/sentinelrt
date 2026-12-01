"""Check load-run metadata independently of graph policy observations."""
import json, pathlib
from graph_audit import audit, load
from contract_audit import require

def verify_meta(m, count, suite):
    require(isinstance(m,dict) and set(m)==set('schema suite requested_workers ready_workers limit_seconds graph_exit expired interrupted graph_wall_us workers result'.split()),'load metadata schema')
    numeric=('schema','requested_workers','ready_workers','limit_seconds','graph_exit','expired','interrupted','graph_wall_us')
    require(all(type(m[k]) is int for k in numeric),'load metadata types')
    require(m['schema']==1 and m['suite']==suite and m['requested_workers']==count and 0<=count<=8 and 5<=m['limit_seconds']<=120,'load identity')
    require(m['ready_workers']==count and m['graph_exit']==0 and m['expired']==m['interrupted']==0 and 0<m['graph_wall_us']<=(m['limit_seconds']*1000000+100000),'load run incomplete')
    require(isinstance(m['workers'],list) and len(m['workers'])==count,'worker count')
    for i,w in enumerate(m['workers']):
        require(isinstance(w,dict) and set(w)==set('id valid wall_us cpu_us iterations checksum expired'.split()),'worker schema')
        require(all(type(v) is int for v in w.values()),'worker types')
        require(w['id']==i and w['valid']==1 and w['expired']==0 and w['iterations']>0 and w['iterations']%8192==0 and 0<=w['checksum']<=2**32-1,'worker invalid')
        require(w['wall_us']>=m['graph_wall_us'] and 0<w['cpu_us']<=w['wall_us']+10000,'worker timing invalid')
    require(m['result']=='PASS','wrapper reported failure')
    cpu=sum(w['cpu_us'] for w in m['workers'])
    return {'requested_workers':count,'graph_wall_us':m['graph_wall_us'],'worker_cpu_us_total':cpu,'worker_cpu_to_graph_wall_ratio':cpu/m['graph_wall_us'],'scope':'Worker CPU intervals include launch/cleanup; ratio is not target-wide utilisation.'}

def audit_level(folder,count,backend):
    folder=pathlib.Path(folder); result={}
    for suite in ('regression','boundary'):
        require((folder/f'{suite}-exit.txt').read_text().strip()=='0',f'{suite}: load wrapper nonzero')
        meta=verify_meta(json.loads((folder/f'{suite}-load.json').read_text()),count,suite)
        summary=audit(load(folder/f'{suite}.jsonl'),suite,backend)
        result[suite]={'load':meta,'audit':summary}
    return result

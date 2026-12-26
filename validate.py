import json,hashlib,math,collections
from pathlib import Path
p=Path(__file__).resolve().parent;data={x['id']:x for x in (json.loads(s) for s in (p/'replay_trace.jsonl').read_text().splitlines())};r=json.loads((p/'replay_results.json').read_text());portable=json.loads((p/'portable_replay.json').read_text())
assert len(data)==148 and len(r['train_ids'])==88 and len(r['test_ids'])==60 and set(r['train_ids']).isdisjoint(r['test_ids']) and set(data)==set(r['train_ids'])|set(r['test_ids'])
assert portable['policy']==r['policy'] and portable['test']==r['test'];count=0
for name,m in r['test'].items():
 assert set(x['id'] for x in m['rows'])==set(r['test_ids']);cost=0.;correct=0;calls=0;switches=0;last=None
 for rr in m['rows']:
  src=data[rr['id']];routes=rr['routes'];assert routes;expected=sum(src['outcomes'][tier]['s'] for tier in routes);assert abs(rr['warm_s']-expected)<1e-10;status=src['outcomes'][routes[-1]]['status'];assert rr['status']==status;correct+=status=='correct';cost+=expected;calls+=len(routes)
  for tier in routes:
   switches+=last is not None and tier!=last;last=tier
  if len(routes)>1:assert all(src['outcomes'][tier]['status'] in ('format_fail','length','blank') for tier in routes[:-1])
  count+=1
 assert (correct,calls,switches)==(m['correct'],m['calls'],m['switches']) and abs(cost-m['warm_service_s'])<1e-9
print('PASS',count,'held-out route records, portable equality, disjoint 88/60, no fallback based on wrong/correct')

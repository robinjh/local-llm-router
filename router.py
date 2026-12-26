"""Offline replay over real, matched 3080 measurements. Model outputs are data, never executed."""
import argparse, collections, hashlib, json, math, re, statistics, sys
from pathlib import Path
from decimal import Decimal
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent/'QuantLab'
TIERS={'math':('small','mid','large'),'code':('small','mid')}
FAIL={'length','format_fail','blank'}
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def jsonl(p):return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
def features(prompt):return {'chars':len(prompt),'numbers':len(re.findall(r'\d+(?:\.\d+)?',prompt))}
def split(rows):
 groups=collections.defaultdict(list)
 for x in rows:groups[x['task']].append(x)
 train=[];test=[]
 for g in sorted(groups):
  v=sorted(groups[g],key=lambda x:digest(('split-applied-ai-v1:'+x['id']).encode()))
  k=int(len(v)*.6);train+=v[:k];test+=v[k:]
 assert not {x['id'] for x in train}&{x['id'] for x in test}
 return train,test
def choose(policy,feat,task):
 tiers=TIERS[task]
 if policy['kind']=='fixed':return tiers[min(policy['index'],len(tiers)-1)]
 return policy['short'] if feat[policy['feature']]<=policy['threshold'] else policy['long']
def route(policy,x):
 """Only pre-inference features + syntax rejection visible to decision logic; no gold truth."""
 t=x['task']; tiers=TIERS[t]; first=choose(policy,x['features'],t); used=[first]
 if policy.get('fallback'):
  while x['outcomes'][used[-1]]['status'] in FAIL:
   i=tiers.index(used[-1])+1
   if i>=len(tiers):break
   used.append(tiers[i])
 # No escalation for well-formed wrong answers, which cannot be known at runtime.
 return used
def metrics(policy,rows):
 n=len(rows); correct=0; seconds=0.; uses=collections.Counter(); route_rows=[]; last=None; switches=0
 for x in sorted(rows,key=lambda z:digest(('arrival:'+z['id']).encode())):
  p=policy[x['task']] if 'kind' not in policy else policy
  used=route(p,x); out=x['outcomes']; status=out[used[-1]]['status']; cost=sum(out[k]['s'] for k in used)
  correct+=status=='correct';seconds+=cost;uses.update(used)
  for k in used:
   if last is not None and k!=last:switches+=1
   last=k
  route_rows.append({'id':x['id'],'task':x['task'],'routes':used,'status':status,'warm_s':cost})
 return {'n':n,'correct':correct,'accuracy':correct/n,'warm_service_s':seconds,'mean_warm_s':seconds/n,'calls':sum(uses.values()),'uses':dict(uses),'switches':switches,'switch_penalty_sensitivity':{str(p):seconds+switches*p for p in (0,1,3,10)},'rows':route_rows}
def candidates(rows,task):
 tiers=TIERS[task]
 for fb in (False,True):
  for i in range(len(tiers)):yield {'kind':'fixed','index':i,'fallback':fb}
  for f in ('chars','numbers'):
   vals=sorted(set(x['features'][f] for x in rows)); cuts=sorted({vals[int((len(vals)-1)*q)] for q in (.2,.4,.6,.8)})
   for cut in cuts:
    for i in range(len(tiers)):
     for j in range(i+1,len(tiers)):
      yield {'kind':'threshold','feature':f,'threshold':cut,'short':tiers[i],'long':tiers[j],'fallback':fb}
def fit(train):
 config={};audit={}
 for task in TIERS:
  rows=[x for x in train if x['task']==task]; ms=[(p,metrics(p,rows)) for p in candidates(rows,task)]
  # Preset quality tolerance: at most two training errors below best candidate. Optimize warm service cost, not test.
  best=max(m['correct'] for _,m in ms); floor=max(0,best-2)
  policy,stat=min((x for x in ms if x[1]['correct']>=floor),key=lambda x:(x[1]['warm_service_s'], -x[1]['correct'],json.dumps(x[0],sort_keys=True)))
  config[task]=policy;audit[task]={'candidates':len(ms),'best_train_correct':best,'train_floor':floor,'chosen_train':{k:v for k,v in stat.items() if k!='rows'}}
 return config,audit
def ingest(root):
 # Reuse the original audited scorer only as verification, not inference.
 sys.path.insert(0,str(root/'external-gsm8k')); from score import score_records
 gpath=root/'external-gsm8k'/'manifest.json'; g=load(gpath); gd=digest(gpath.read_bytes())
 d=root/'from3080'/'T31-3080'; files={'small':d/'coder-normalized'/'Coder3B-Q4_K_M-normalized-template__rows.jsonl','mid':d/'original'/'OmniCoder9B-Q6_K-q4KV__rows.jsonl','large':d/'cold-native'/'Muse-T2-3L-cold-off__rows.jsonl'}
 sources={'math_manifest':gd}; by={}; stat={}
 for tier,p in files.items():
  raw=jsonl(p); assert len(raw)==100; proof=score_records(raw,g,gd); assert proof['all_planned_present'] and proof['recorded']==100 and proof['run']['kind']=='live'; by[tier]={x['id']:x for x in raw};stat[tier]={x['id']:x['status'] for x in proof['details']};sources['math_'+tier]=digest(p.read_bytes())
 assert [sum(v=='correct' for v in stat[k].values()) for k in TIERS['math']]==[58,96,91]
 out=[]
 for x in g['rows']:
  i=x['id']; out.append({'id':'M:'+i,'task':'math','features':features(x['prompt']),'outcomes':{k:{'status':stat[k][i],'s':by[k][i]['elapsed_s']} for k in TIERS['math']}})
 mp=root/'T45-bug-localization-prep'/'manifest-v3.json'; m=load(mp);md=digest(mp.read_bytes());sources['code_manifest']=md
 d=root/'from3080'/'T45-bug-localization'; files={'small':d/'Coder3B-Q4_K_M__rows.jsonl','mid':d/'OmniCoder9B-Q6_K-Q4KV__rows.jsonl'}; by={}
 for k,p in files.items():
  rows=jsonl(p); assert len(rows)==48 and len({x['id'] for x in rows})==48; by[k]={x['id']:x for x in rows};sources['code_'+k]=digest(p.read_bytes())
 for x in m['items']:
  outcomes={}
  for k in files:
   r=by[k][x['id']]; assert r['manifest_sha256']==md and r['prompt_sha256']==x['prompt_sha256'] and r['finish_reason']=='stop'; marker=re.fullmatch(r'FINAL: ([ABCD])',r['raw'].strip().splitlines()[-1]); status='correct' if marker and marker[1]==x['expected_answer'] else ('wrong' if marker else 'format_fail'); assert status==r['status'];outcomes[k]={'status':status,'s':r['elapsed_s']}
  out.append({'id':'C:'+x['id'],'task':'code','features':features(x['prompt']),'outcomes':outcomes})
 assert [sum(x['outcomes'][k]['status']=='correct' for x in out if x['task']=='code') for k in files]==[16,48]
 assert len(out)==148 and len({x['id'] for x in out})==148 and all(math.isfinite(o['s']) and o['s']>=0 for x in out for o in x['outcomes'].values());return out,sources
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--out',type=Path,default=HERE/'replay_results.json');ap.add_argument('--trace',type=Path,help='portable normalized trace JSONL');ap.add_argument('--route',choices=TIERS);ap.add_argument('--prompt');args=ap.parse_args()
 if args.route:
  p=load(args.out)['policy'][args.route];print(json.dumps({'first_model':choose(p,features(args.prompt or ''),args.route),'fallback_if_syntax_rejected':p.get('fallback',False)}));return
 rows,sources=(jsonl(args.trace),{'portable_trace_sha256':digest(args.trace.read_bytes())}) if args.trace else ingest(args.root); assert len(rows)==148 and len({x['id'] for x in rows})==148; train,test=split(rows);policy,audit=fit(train)
 baselines={k:{'kind':'fixed','index':i,'fallback':False} for i,k in enumerate(('always_small','always_mid','always_largest_available'))};baselines['syntax_cascade']={'kind':'fixed','index':0,'fallback':True};baselines['frozen_router']=policy
 out={'method':'counterfactual serial warm-service trace replay, NOT live router timing','safety':'no gold in route; no claim of quality on unseen domains; no inferred switching time','source_sha256':sources,'train_ids':[x['id'] for x in train],'test_ids':[x['id'] for x in test],'policy':policy,'fit_audit':audit,'test':{k:metrics(p,test) for k,p in baselines.items()},'per_task':{t:{k:{q:v for q,v in metrics(p,[x for x in test if x['task']==t]).items() if q!='rows'} for k,p in baselines.items()} for t in TIERS}}
 args.out.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');(args.out.parent/'replay_trace.jsonl').write_text('\n'.join(json.dumps(x) for x in rows)+'\n',encoding='utf-8') if not args.trace else None;print(json.dumps({k:{q:v for q,v in m.items() if q in ('correct','n','warm_service_s','calls','switches')} for k,m in out['test'].items()},indent=2))
if __name__=='__main__':main()


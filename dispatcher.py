"""Runtime-independent dispatcher. Caller injects an authorized local model callback."""
import re,json
from router import choose,features,TIERS
NUM=re.compile(r'[+-]?(?:(?:[0-9]{1,3}(?:,[0-9]{3})+)|[0-9]+)(?:\.[0-9]+)?')
def rejected(task,reply):
 if reply.get('finish_reason')!='stop':return True
 text=reply.get('raw','')
 if not isinstance(text,str) or not text.strip():return True
 line=text.rstrip().splitlines()[-1]
 if task=='math':return text.count('####')!=1 or not line.startswith('#### ') or NUM.fullmatch(line[5:]) is None
 return text.count('FINAL:')!=1 or re.fullmatch(r'FINAL: [ABCD]',line) is None
def dispatch(policy,task,prompt,call):
 """No gold labels. A transport error is not retried. No server or network is operated here."""
 selected=choose(policy,features(prompt),task);calls=[]
 while True:
  answer=call(selected,prompt);calls.append(selected)
  if not isinstance(answer,dict) or answer.get('transport_error') or answer.get('finish_reason') not in ('stop','length','max_tokens','context_length','max_length','model_length'):
   return {'attempts':calls,'outcome':'transport_or_protocol_failure','reply':answer}
  if not rejected(task,answer):return {'attempts':calls,'outcome':'accepted_format_only','reply':answer}
  tiers=TIERS[task];i=tiers.index(selected)+1
  if not policy.get('fallback') or i==len(tiers):return {'attempts':calls,'outcome':'format_rejected','reply':answer}
  selected=tiers[i]

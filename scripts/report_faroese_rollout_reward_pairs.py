import collections,hashlib,json
from pathlib import Path
from statistics import mean
from scripts.prepare_faroese_rollout_reward_pairs import ROOT
from post_training.faroese.reward import RewardConfig,reward
from post_training.faroese.dense_reward import dense_reward

def main():
 data=json.loads((ROOT/'dataset.json').read_text());fs=json.loads((ROOT/'whole-features.json').read_text());vals=json.loads((ROOT/'obligation-results.json').read_text());scores={}
 for r in data['rows']:
  id=r['id'];f=fs[id]
  old=reward(r['source'],r['text'],f['semantic'],f['quality'],f['checker'],RewardConfig(.6,0,20,.5))
  raw=None if old['reward'] is None else .6*old['semantic']+.4*old['language_reward']
  votes=[[vals[id+':'+oid+':'+str(i)] for i in range(3)] for oid,_ in data['obligations']]
  additions=[vals[id+':additions:'+str(i)] for i in range(3)]
  dense=dense_reward(r['source'],r['text'],votes,additions,f['checker'])
  scores[id]=dict(capped=old['reward'],uncapped_binary=raw,dense=dense['reward'],components=dense,obligations={oid:vs for (oid,_),vs in zip(data['obligations'],votes)},additions=additions)
 outcomes=[];summary={}
 for p in data['pairs']:
  out=dict(p)
  for method in ('capped','uncapped_binary','dense'):
   a=scores[p['before']][method];b=scores[p['after']][method];d=None if a is None or b is None else b-a
   outcome='unresolved' if d is None else 'tie' if abs(d)<1e-9 else 'right' if (d>0)==(p['expected']=='increase') else 'wrong'
   # not_increase allows ties, but keep ties visible in summaries
   out[method]=dict(delta=d,outcome=outcome)
  outcomes.append(out)
 for kind in ('semantic_fix','semantic_two_fixes','language_fix','combined_fixes','new_name_error','padding','duplication'):
  subset=[p for p in outcomes if p['after'].split('-',1)[1]==kind]
  summary[kind]={method:dict(collections.Counter(p[method]['outcome'] for p in subset),mean_delta=mean(p[method]['delta'] for p in subset if p[method]['delta'] is not None) if any(p[method]['delta'] is not None for p in subset) else None) for method in ('capped','uncapped_binary','dense')}
 result=dict(summary=summary,scores=scores,pairs=outcomes)
 (ROOT/'comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

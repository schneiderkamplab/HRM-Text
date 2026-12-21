"""Post-hoc dedup safeguard diagnostic; not new independent validation."""
import asyncio,json,random
from scripts import calibrate_faroese_reward as cal
from scripts.prepare_faroese_rollout_reward_pairs import ROOT,freeze
from scripts.test_faroese_rollout_reward_pairs import OBLIGATION,ADDITIONS
from post_training.faroese.dense_reward import canonical_semantic_text,dense_reward

async def main():
 cal.ROOT=ROOT
 data=json.loads((ROOT/'dataset.json').read_text());old=json.loads((ROOT/'obligation-results.json').read_text());fs=json.loads((ROOT/'whole-features.json').read_text())
 rows=list(data['rows'])
 for r in data['rows']:
  if r['kind']=='base':rows.append(dict(r,id=str(r['seed'])+'-padding_once',kind='padding_once',text=r['text']+' Pip hugdi at rakettum.'))
 # Only reuse an actually identical input under identical model/prompt/settings.
 exact={r['text']:r['id'] for r in data['rows']};canonical_ids={};extra={}
 for r in rows:
  text=canonical_semantic_text(r['text'])
  if text in exact:canonical_ids[r['id']]=exact[text]
  else:
   cid=next((k for k,v in extra.items() if v['text']==text),r['id']+'-canonical')
   extra[cid]=dict(r,id=cid,text=text,split='dedup-extra');canonical_ids[r['id']]=cid
 freeze(ROOT/'dedup-supplement.json',dict(reason='After observed padding/duplication failures; not heldout validation. Adds padding_once to distinguish added supported information from repeated padding.',rows=rows,canonical_ids=canonical_ids,new_inputs=list(extra.values())))
 jobs=[]
 for r in extra.values():
  for i in range(3):
   for oid,obligation in data['obligations']:
    jobs.append(cal.job(r['id']+':'+oid+':'+str(i),'semantic',OBLIGATION,cal.pair_input(r)+'\nONLY OBLIGATION TO CHECK:\n'+obligation))
   jobs.append(cal.job(r['id']+':additions:'+str(i),'semantic',ADDITIONS,cal.pair_input(r)))
 random.Random(20261207).shuffle(jobs)
 new=await cal.stage('dedup-obligations',jobs);vals={**old,**new}
 # New once-padded candidates need their own raw checker output.
 ck=await asyncio.to_thread(cal.checker_rows,[dict(r,split='padding-once') for r in rows if r['kind']=='padding_once'])
 out={}
 for r in rows:
  id=r['id'];cid=canonical_ids[id]
  checker=ck[id] if r['kind']=='padding_once' else fs[id]['checker']
  if checker and 'error' in checker:checker=None
  votes=[[vals[cid+':'+oid+':'+str(i)] for i in range(3)] for oid,_ in data['obligations']]
  additions=[vals[cid+':additions:'+str(i)] for i in range(3)]
  out[id]=dict(canonical_id=cid,**dense_reward(r['source'],r['text'],votes,additions,checker))
 freeze(ROOT/'dedup-scores.json',out)
 comparisons=[]
 for seed in range(1001,1011):
  for before,after in [('base','duplication'),('padding_once','padding')]:
   a=out[f'{seed}-{before}']['reward'];b=out[f'{seed}-{after}']['reward'];comparisons.append(dict(seed=seed,before=before,after=after,delta=None if a is None or b is None else b-a))
 freeze(ROOT/'dedup-comparison.json',comparisons)
 print(json.dumps(comparisons,indent=2))
if __name__=='__main__':asyncio.run(main())

"""Resume unreviewed source samples as family-level full-context screens."""
import asyncio,json,os
from collections import defaultdict,Counter
from pathlib import Path
import httpx
from audit_pipeline.runtime import run
from dfm12.io import load,write_json,file_hash
from scripts.dfm16_staged_audit import StagedAudit
from scripts.dfm16_experiment_transport import Budget,ExperimentClient
from scripts.queue_dfm16_stories_qwen import prepare_stage,audited_records
from scripts.audit_dfm15_helpful_inventory import ROOT,PROMPT
GROUP_PROMPT='''You are screening a small set of complete training examples from ONE source family. Inspect EVERY example and all assistant history. Return reject if ANY example meets the flag criteria below. Return accept only if NONE does. This is one source-sample verdict, not independent per-example judgments.\n'''+PROMPT
class Screen(StagedAudit):
 def prepare(self,row):
  return dict(model='odin-2-large',temperature=0,max_completion_tokens=32,reasoning_effort='none',include_reasoning=False,messages=[dict(role='system',content=GROUP_PROMPT),dict(role='user',content=json.dumps(row['evidence'],ensure_ascii=False))])
def prepare():
 stage=ROOT/'group-screen'
 if (stage/'inputs.json').exists():return load(stage/'inputs.json')
 completed={};pins={}
 for p in (ROOT/'screen/audit').glob('*/results.jsonl'):
  pins[str(p)]=file_hash(p)
  for line in p.read_text().splitlines():
   r=json.loads(line)
   if r.get('review',{}).get('decision') in ('accept','reject'):completed[r['input_id']]=r
 groups=defaultdict(list)
 for r in load(ROOT/'samples.json'):
  if r['id'] not in completed:groups[r['family']].append(r)
 records=[dict(id=f+'/group',audit_id=f+'/group',family=f,sample_ids=[r['id'] for r in rr],evidence=dict(source_family=f,examples=[dict(id=r['id'],prompt=r['prompt'],response=r['response']) for r in rr])) for f,rr in sorted(groups.items())]
 write_json(stage/'inputs.json',records);write_json(ROOT/'individual-completed.json',list(completed.values()))
 write_json(ROOT/'group-protocol.json',dict(prompt=GROUP_PROMPT,source_samples_sha256=file_hash(ROOT/'samples.json'),individual_result_pins=pins,completed_individual=len(completed),remaining_samples=sum(len(r['sample_ids']) for r in records),groups=len(records),model='odin-2-large',concurrency=64,rpm=100,retries=1,script_sha256=file_hash(Path(__file__)),note='Original individual screen stopped on shared ledger lock contention. Added sent-time SQLite index without changing rate limit. Remaining samples grouped by family. Group flags require individual manual assessment; no removal or certification.'))
 return records
async def main():
 stage=ROOT/'group-screen';records=prepare();prepare_stage(stage,records,'source_family_alignment_screen')
 endpoint='https://api.odincore.ai/v1';adapter=Screen(stage,stage/'audit',endpoint);adapter.model='odin-2-large'
 budget=Budget(Path('data/dfm16/staged-stories-v3-20261029/odin-requests.sqlite'))
 async with ExperimentClient(budget,headers={'Authorization':'Bearer '+os.environ['ODIN_API_KEY']},timeout=900,trust_env=False,limits=httpx.Limits(max_connections=64)) as client:await run(adapter,endpoint,64,client=client,prefetch=1)
 results=[]
 for row,result in audited_records(stage):results.append(dict(family=row['family'],sample_ids=row['sample_ids'],decision=result.get('review',{}).get('decision','unresolved'),attempts=result['attempts']))
 write_json(ROOT/'group-results.json',results);print(json.dumps(dict(Counter(r['decision'] for r in results))),flush=True)
if __name__=='__main__':asyncio.run(main())

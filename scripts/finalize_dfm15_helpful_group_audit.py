"""Finalize caller-owned aggregate state only after validating every chunk receipt."""
from collections import Counter
from dfm12.io import load,write_json,file_hash,rows
from scripts.audit_dfm15_helpful_groups import ROOT,Screen
from scripts.queue_dfm16_stories_qwen import audited_records

def main():
 stage=ROOT/'group-screen';adapter=Screen(stage,stage/'audit','https://api.odincore.ai/v1');adapter.model='odin-2-large';count=0
 for job in load(stage/'manifest.json')['chunks']:
  folder=stage/'audit'/job['job_id'];adapter.verify_receipt(job,folder)
  source=list(rows(stage/job['input']));result=list(rows(folder/'results.jsonl'))
  assert len(result)==job['rows'] and len({r['audit_id'] for r in result})==len(result)
  assert {r['audit_id'] for r in result}=={r['audit_id'] for r in source}
  assert file_hash(stage/job['input'])==job['sha256'];count+=len(result)
 write_json(stage/'audit/pipeline/state.json',dict(phase='complete',rows=count,completion_basis='All chunk input/result/stage receipts and exact ID coverage verified; caller aggregate marker recovered after reporting-only error. No new model requests.'))
 results=[dict(family=row['family'],sample_ids=row['sample_ids'],decision=r.get('review',{}).get('decision','unresolved'),attempts=r['attempts']) for row,r in audited_records(stage)]
 write_json(ROOT/'group-results.json',results);print(dict(Counter(r['decision'] for r in results)))
if __name__=='__main__':main()

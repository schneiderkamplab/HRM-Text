"""Read-only reconciliation of full-scale story receipts and frozen dependencies."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from dfm12.io import load,rows,write_json,file_hash
ROOT=Path('data/dfm16/english-production-fullscale-v1-20261030');OUT=Path('data/dfm16/open-work-v1-20261130/simplestories')
def inspect(job):
 folder=ROOT/'production/audit'/job['job_id'];receipt=folder/'receipt.json'
 if not receipt.exists():return dict(job_id=job['job_id'],status='partial' if folder.exists() else 'unstarted',rows=job['rows'])
 try:
  r=load(receipt);assert r['input_sha256']==job['sha256'];assert file_hash(ROOT/'production'/job['input'])==job['sha256'];assert file_hash(folder/'results.jsonl')==r['results_sha256'];inputs={x['audit_id'] for x in rows(ROOT/'production'/job['input'])};results=list(rows(folder/'results.jsonl'));assert len(results)==job['rows'] and {x['audit_id'] for x in results}==inputs
  for p,h in r.get('stage_artifacts',{}).items():assert file_hash(ROOT/'production/audit'/p)==h
  return dict(job_id=job['job_id'],status='verified_complete',rows=job['rows'],counts=dict(Counter(x['status'] for x in results)),model=r['model'])
 except Exception as e:return dict(job_id=job['job_id'],status='receipt_hold',error=type(e).__name__+': '+str(e)[:250])
def main():
 OUT.mkdir(exist_ok=True);a=load(ROOT/'dual-generation/assignment.json');pins=[dict(path=p,expected=h,actual=file_hash(p),matches=file_hash(p)==h) for p,h in a['pins'].items()];write_json(OUT/'freeze-check.json',dict(pins=pins,assignment_sha256=file_hash(ROOT/'dual-generation/assignment.json'),resume_allowed=all(p['matches'] for p in pins),odin_complete=load(ROOT/'dual-generation/odin/status.json')['phase']=='complete'))
 counts=Counter();done=[];jobs=load(ROOT/'production/manifest.json')['chunks']
 with ThreadPoolExecutor(max_workers=16) as pool:
  for f in as_completed([pool.submit(inspect,j) for j in jobs]):
   r=f.result();done.append(r);counts[r['status']]+=1
   if len(done)%50==0:write_json(OUT/'status.json',dict(phase='reconciling',chunks=len(done),total=len(jobs),counts=dict(counts)))
 write_json(OUT/'receipt-reconciliation.json',dict(chunks=done,counts=dict(counts),resume_blockers=[p for p in pins if not p['matches']],original_assignment_preserved=True));write_json(OUT/'status.json',dict(phase='reconciled_resume_held' if not all(p['matches'] for p in pins) else 'reconciled',counts=dict(counts)))
if __name__=='__main__':main()

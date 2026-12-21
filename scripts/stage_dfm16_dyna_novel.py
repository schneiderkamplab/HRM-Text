"""Publish overlap-filtered legacy pools and pending semantic-audit inputs."""
from pathlib import Path
from collections import defaultdict,Counter
import json,hashlib
import numpy as np
from dfm12.io import load,write_json,file_hash,lock
from scripts.prepare_dfm16_dyna_refresh import ROOT
FIELDS=('inst_start','inst_len','resp_start','resp_len')

def novel_indices(row,excluded):
 return [x['target_message_index'] for x in row['target_fingerprints'] if x['sha256'] not in excluded]

def main():
 with lock(ROOT/'.novel-stage.lock'):
  overlap=load(ROOT/'inherited-overlap-summary.json');assert overlap['status']=='complete','Unresolved inherited pools: do not claim deduplication complete'
  base=set(overlap['matching_hashes']);legacy=load(ROOT/'legacy-accepted-target-fingerprints.json');by_path=defaultdict(list)
  for row in legacy:
   if row['sha256'] not in base:by_path[row['path']].append(row['index'])
  source_receipts=[]
  for source in load('logs/dfm16/dyna-audit-sample-20261027/accepted-summary.json')['sources']:
   original=Path(source['tokenized_path']);out=ROOT/'legacy-accepted'/source['repo_id'].replace('/','__');counts=Counter()
   for p in sorted(original.glob('*/*/inst_len.npy')):
    src=p.parent;idx=np.array(by_path[str(src)],dtype=np.int64)
    if not len(idx):continue
    dst=out/'tokenized'/src.relative_to(original);dst.mkdir(parents=True,exist_ok=True)
    for field in FIELDS:np.save(dst/(field+'.npy'),np.load(src/(field+'.npy'),mmap_mode='r')[idx])
    backing=dst/'tokens.npy'
    if not backing.exists():backing.symlink_to((src/'tokens.npy').resolve())
    counts['rows']+=len(idx);counts['tokens']+=int(np.load(dst/'inst_len.npy').sum()+np.load(dst/'resp_len.npy').sum())
   r={**source,'rows':counts['rows'],'tokens':counts['tokens']}
   r.update(tokenized_path=str(out/'tokenized'),inherited_exact_overlap_checked=True,overlap_scope=overlap['scope'],original_prepared_receipt=str(original.parent/'prepared.json'),original_rows=source['rows'],removed_duplicate_targets=source['rows']-counts['rows'],sampled=False,shared_immutable_token_backing=True)
   write_json(out/'prepared.json',r);source_receipts.append(r)
  write_json(ROOT/'legacy-accepted-summary.json',dict(sources=source_receipts,rows=sum(r['rows'] for r in source_receipts),tokens=sum(r['tokens'] for r in source_receipts),removed_duplicate_targets=sum(r['removed_duplicate_targets'] for r in source_receipts),sampled=False))
  excluded=base|{x['sha256'] for x in legacy};out=ROOT/'novel-audit-inputs';out.mkdir(exist_ok=True);pending=[];chunks=[];counts=Counter();source_counts=defaultdict(Counter)
  def flush():
   if not pending:return
   name=f'chunks/{len(chunks):05}.jsonl';dest=out/name;dest.parent.mkdir(exist_ok=True)
   with dest.open('w') as f:
    for row in pending:f.write(json.dumps(row,ensure_ascii=False)+'\n')
   chunks.append(dict(job_id=f'dyna-v2-novel-{len(chunks):05}',input=name,rows=len(pending),task='instruction',sha256=file_hash(dest)));pending.clear()
  with (ROOT/'inherited-duplicate-conversations.jsonl').open('w') as removed:
   for chunk in load(ROOT/'audit-inputs/manifest.json')['chunks']:
    path=ROOT/'audit-inputs'/chunk['input'];assert file_hash(path)==chunk['sha256']
    for line in path.open():
     row=json.loads(line);ix=novel_indices(row,excluded);key=row['provenance']['repo']+'/'+row['provenance']['component'];counts['input_conversations']+=1;source_counts[key]['input_conversations']+=1
     if not ix:
      counts['all_targets_inherited_or_legacy']+=1;source_counts[key]['all_targets_inherited_or_legacy']+=1;removed.write(json.dumps(dict(id=row['id'],provenance=row['provenance'],reason='all native targets match inherited/legacy pools'),ensure_ascii=False)+'\n');continue
     row['eligible_target_message_indices']=ix;pending.append(row);counts['audit_conversations']+=1;counts['eligible_target_occurrences']+=len(ix);source_counts[key]['audit_conversations']+=1
     if len(pending)==256:flush()
  flush();write_json(out/'manifest.json',dict(status='ready_for_semantic_audit',chunks=chunks));write_json(out/'readiness.json',dict(status='ready_for_semantic_audit_not_training',manifest_sha256=file_hash(out/'manifest.json'),overlap_summary_sha256=file_hash(ROOT/'inherited-overlap-summary.json'),within_new_target_dedup='Select first accepted owner only at final materialization; never let a rejected conversation consume a shared target.'))
  write_json(ROOT/'novel-summary.json',dict(counts=dict(counts),sources={k:dict(v) for k,v in source_counts.items()},chunks=len(chunks),training_ready=False,sampled=False))
  handoff=load(ROOT/'audit-handoff.json');command=handoff['command'];command[command.index('--root')+1]=str(out);handoff['root']=str(out);write_json(ROOT/'audit-handoff.json',handoff);print(dict(counts),flush=True)
if __name__=='__main__':main()

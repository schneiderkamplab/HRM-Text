"""Materialize reviewed, novel targets and perform ordinary sharded tokenization."""
import json,os,subprocess,sys
from pathlib import Path
from collections import Counter,defaultdict
from dfm12.io import load,write_json,file_hash,lock
from scripts.prepare_dfm16_dyna_refresh import ROOT
from dfm12.io import rows as read_rows
from audit_pipeline.dfm14 import Audit
from audit_pipeline import review

def select_accepted_targets(row,seen):
 allowed=set(row['eligible_target_message_indices']);selected=[]
 for target in row['target_fingerprints']:
  if target['target_message_index'] not in allowed or target['sha256'] in seen:continue
  seen.add(target['sha256']);selected.append(target['target_message_index'])
 return selected

def main():
 with lock(ROOT/'.finalization.lock'):
  plan=load(ROOT/'selection.json');inputs=ROOT/'novel-audit-inputs';audit=ROOT/'audit';manifest=load(inputs/'manifest.json');seen=set();counts=Counter();outputs={};source_counts=defaultdict(Counter)
  pin=load(ROOT/'implementation-receipt.json');assert file_hash(plan['tokenizer'])==pin['tokenizer_sha256'];assert file_hash(plan['template'])==pin['template_sha256']
  # Append-only audit journals are verified; a rejected row never consumes a target.
  try:
   for chunk in manifest['chunks']:
    src=inputs/chunk['input'];folder=audit/chunk['job_id'];receipt=load(folder/'receipt.json');assert receipt['model']==Audit.model and receipt['policy']==review.VERSION;assert file_hash(src)==chunk['sha256']==receipt['input_sha256'];assert file_hash(folder/'results.jsonl')==receipt['results_sha256'];reviews=list(read_rows(folder/'results.jsonl'));by={r['audit_id']:r for r in reviews};assert len(by)==len(reviews)==chunk['rows']
    rows=list(read_rows(src));assert set(by)=={r['audit_id'] for r in rows}
    for row in rows:
     verdict=by[row['audit_id']]
     if verdict['status']!='reviewed':counts['unresolved']+=1;continue
     decision=verdict['review']['decision'];assert decision in ('accept','reject');counts[decision]+=1
     if decision!='accept':continue
     key=row['provenance']['repo'].replace('/','__')+'__'+row['provenance']['component'];selected=select_accepted_targets(row,seen);source_counts[key]['accepted_conversations']+=1
     for ix in selected:
      n=source_counts[key]['targets'];part=n//8192;identity=(key,part)
      if identity not in outputs:
       path=ROOT/'accepted'/key/'input'/f'part-{part:05}.jsonl';path.parent.mkdir(parents=True,exist_ok=True);outputs[identity]=path.open('w')
      # Full preceding context is preserved; only the designated assistant is supervised.
      value=dict(messages=row['messages'][:ix+1],target_message_index=ix,provenance=row['provenance'],audit_id=row['audit_id']);outputs[identity].write(json.dumps(value,ensure_ascii=False)+'\n');source_counts[key]['targets']+=1;counts['accepted_unique_targets']+=1
  finally:
   for f in outputs.values():f.close()
  write_json(ROOT/'acceptance-summary.json',dict(counts=dict(counts),sources={k:dict(v) for k,v in source_counts.items()},sampled=False))
  for key,c in source_counts.items():
   if not c['targets']:continue
   out=ROOT/'accepted'/key
   subprocess.run([sys.executable,'-m','scripts.tokenize_chat_template',str(out/'input'),'-o',str(out/'tokenized'),'--tokenizer-path',plan['tokenizer'],'--chat-template',plan['template'],'--workers','128'],check=True,env={**os.environ,'TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
   import numpy as np
   rows=tokens=0
   for path in (out/'tokenized').glob('*/inst_len.npy'):
    inst=np.load(path,mmap_mode='r');resp=np.load(path.parent/'resp_len.npy',mmap_mode='r');assert len(inst)==len(resp);assert np.all(inst+resp<=4097);rows+=len(inst);tokens+=int((inst+resp).sum())
   assert rows==c['targets'];write_json(out/'prepared.json',dict(rows=rows,tokens=tokens,repeat=1,sampled=False,tokenized_path=str(out/'tokenized'),tokenizer_sha256=file_hash(plan['tokenizer']),template_sha256=file_hash(plan['template']),semantic_audit=True,inherited_overlap_checked=True,within_accepted_target_overlap_checked=True))
  write_json(ROOT/'completed.json',dict(status='accepted_sources_prepared_not_sampled',counts=dict(counts),legacy=load(ROOT/'legacy-accepted-summary.json'),unresolved_withheld=counts['unresolved']))
if __name__=='__main__':main()

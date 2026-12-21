"""Trace declared safety provenance into Dolci's flattened no-tools mixture by ID."""
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
from dfm12.io import write_json
ROOT=Path('data/dfm15-helpful/full-source-audit-v1')
def main():
 labels={}
 for p in sorted(Path('data/downloads/datasets/dolci_instruct_sft').rglob('*.parquet')):
  for b in pq.ParquetFile(p).iter_batches(columns=['id','source_dataset','domain']):
   for r in b.to_pylist():
    if r['domain']=='Safety':
     if r['id'] in labels and labels[r['id']]!=r['source_dataset']:raise ValueError('ID collision')
     labels[r['id']]=r['source_dataset']
 files=[];totals=Counter();examples={}
 for p in sorted(Path('data/downloads/datasets/dolci_instruct_sft_no_tools').rglob('*.parquet')):
  counts=Counter();offset=0
  for b in pq.ParquetFile(p).iter_batches(columns=['id','source']):
   for r in b.to_pylist():
    if r['id'] in labels:
     label=labels[r['id']];counts[label]+=1
     if label not in examples:examples[label]=dict(file=str(p),row=offset,id=r['id'],source=r['source'])
    offset+=1
  totals.update(counts);files.append(dict(file=str(p),raw_rows=offset,safety_id_matches=dict(counts)))
 write_json(ROOT/'dolci-no-tools-safety-lineage.json',dict(known_dolci_safety_unique_ids=len(labels),matched=dict(totals),files=files,examples=examples,limitations='Exact ID joins to declared Dolci Safety domain, not full-content equality verification or tokenized target mapping. No removals.'))
 print(dict(totals),flush=True)
if __name__=='__main__':main()

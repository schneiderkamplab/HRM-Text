"""Exact role/content matching of declared Dolci safety data into no-tools data."""
import hashlib,json
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
from dfm12.io import write_json
ROOT=Path('data/dfm15-helpful/full-source-audit-v1')
def fingerprint(messages):
 return hashlib.sha256(json.dumps([(m['role'],m['content']) for m in messages],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def main():
 ref={};ids={};duplicates=0
 for p in sorted(Path('data/downloads/datasets/dolci_instruct_sft').rglob('*.parquet')):
  for b in pq.ParquetFile(p).iter_batches(batch_size=1024,columns=['id','messages','source_dataset','domain']):
   for r in b.to_pylist():
    if r['domain']!='Safety':continue
    h=fingerprint(r['messages']);label=r['source_dataset'];ids[r['id']]=label
    if h in ref:duplicates+=1
    ref.setdefault(h,set()).add(label)
 print('reference',len(ref),flush=True);tot=Counter();files=[]
 for p in sorted(Path('data/downloads/datasets/dolci_instruct_sft_no_tools').rglob('*.parquet')):
  c=Counter();idcounts=Counter();mismatch=Counter();offset=0;matches=[]
  for b in pq.ParquetFile(p).iter_batches(batch_size=1024,columns=['id','messages']):
   for r in b.to_pylist():
    h=fingerprint(r['messages']);labels=ref.get(h)
    if labels:
     label='|'.join(sorted(labels));c[label]+=1;matches.append(dict(raw_row=offset,id=r['id'],labels=sorted(labels),role_content_sha256=h))
    if r['id'] in ids:
     idcounts[ids[r['id']]]+=1
     if ids[r['id']] not in (labels or set()):mismatch[ids[r['id']]]+=1
    offset+=1
  out=ROOT/'content-lineage'/f'{p.stem}.json';write_json(out,matches);files.append(dict(file=str(p),raw_rows=offset,exact_content_matches=dict(c),id_matches=dict(idcounts),id_content_mismatch=dict(mismatch),matches=str(out)));tot.update(c);print(p.name,dict(c),flush=True)
 write_json(ROOT/'dolci-no-tools-content-lineage.json',dict(method='Exact ordered (role, content) equality via SHA256; ignores null tools metadata but includes system messages. Full reservoir scan, no tokenized-target mapping or removals.',reference_unique_fingerprints=len(ref),reference_duplicate_fingerprints=duplicates,matches=dict(tot),files=files))
if __name__=='__main__':main()

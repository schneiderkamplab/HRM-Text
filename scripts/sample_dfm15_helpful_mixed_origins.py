"""Small provenance-stratified raw-conversation checks in broad mixtures."""
import hashlib,json
from pathlib import Path
import pyarrow.parquet as pq
from dfm12.io import load,write_json
ROOT=Path('data/dfm15-helpful/full-source-audit-v1')
SPECS={'allenai_tulu_3_sft_mixture':('source',['wildjailbreak','wildguardmix','coconot','hard_coded','wildchat','oasst1']), 'dolci_instruct_sft':('source_dataset',['wildjailbreak','wildguardmix','coconot','hardcoded','wildchat','openassistant']), 'allenai_tulu_v2_sft_mixture':('dataset',['hard_coded','sharegpt','oasst1','wizardlm']), 'dolci_instruct_sft_no_tools':('source',['known_wildguardmix','known_coconot','hardcoded-olmo'])}
def read_row(path,index):
 q=pq.ParquetFile(path);offset=0
 for group in range(q.num_row_groups):
  n=q.metadata.row_group(group).num_rows
  if index<offset+n:return q.read_row_group(group).slice(index-offset,1).to_pylist()[0]
  offset+=n
 raise IndexError(index)
def main():
 if (ROOT/'mixed-origin-samples.json').exists():return
 samples=[];lineage=load(ROOT/'dolci-no-tools-safety-lineage.json');known={v['id']:k.lower() for k,v in lineage['examples'].items()}
 for family,(key,need) in SPECS.items():
  found={}
  for p in sorted((Path('data/downloads/datasets')/family).rglob('*.parquet')):
   offset=0
   for b in pq.ParquetFile(p).iter_batches(columns=['id',key]):
    for row in b.to_pylist():
     value=str(row[key]).lower()
     for tag in need:
      match=(tag=='known_'+known.get(row['id'],'!')) if tag.startswith('known_') else tag in value
      if match and tag not in found:found[tag]=(p,offset)
     offset+=1
    if len(found)==len(need):break
   if len(found)==len(need):break
  if set(found)!=set(need):raise ValueError((family,set(need)-set(found)))
  for tag,(p,index) in found.items():
   r=read_row(p,index);text=json.dumps(r['messages'],ensure_ascii=False,sort_keys=True)
   samples.append(dict(id=family+':raw:'+tag,family=family,origin=tag,path=str(p),raw_row=index,raw_id=r['id'],provenance={k:r[k] for k in ('source','source_dataset','domain','dataset') if k in r},messages=r['messages'],messages_sha256=hashlib.sha256(text.encode()).hexdigest(),scope='Raw source reservoir conversation; not asserted to map to an admitted tokenized target.'))
 write_json(ROOT/'mixed-origin-samples.json',samples);print(len(samples),flush=True)
if __name__=='__main__':main()

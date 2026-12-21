"""Publish deduplicated target indices over immutable native token backing arrays."""
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from dfm12.io import load,write_json,lock,file_hash
ROOT=Path('data/dfm16/open-work-v1-20261130/prepared-overlap').resolve()
def main():
 with lock(ROOT/'.materialization.lock'):
  result=load(ROOT/'summary.json');assert result['status']=='complete';inventory=load(ROOT/'source-pools.json');seen=set(result['matching_hashes']);inherited=set(seen);summaries=defaultdict(Counter);outputs=defaultdict(list)
  for number,path in enumerate(inventory['paths']):
   repo=inventory['sources'][path];c=summaries[repo];src=Path(path);keep=[]
   for r in load(ROOT/'fingerprints'/f'{number:05}.json'):
    c['original_rows']+=1;h=r['sha256']
    if h in inherited:c['inherited_duplicate_occurrences']+=1
    elif h in seen:c['within_or_cross_addition_duplicate_occurrences']+=1
    else:seen.add(h);keep.append(r['index']);c['rows']+=1;c['tokens']+=r['inst_len']+r['resp_len']
   if keep:
    dst=ROOT/'novel'/repo.replace('/','__')/'tokenized'/f'{number:05}';dst.mkdir(parents=True,exist_ok=True);ix=np.array(keep,dtype=np.int64)
    for field in ('inst_start','inst_len','resp_start','resp_len'):np.save(dst/(field+'.npy'),np.load(src/(field+'.npy'),mmap_mode='r')[ix])
    target=dst/'tokens.npy'
    if not target.exists():target.symlink_to((src/'tokens.npy').resolve())
    outputs[repo].append(dict(original_path=path,path=str(dst),rows=len(keep)))
   if number%20==0:write_json(ROOT/'materialization-status.json',dict(phase='materializing',pools=number,total=len(inventory['paths'])))
  sources=[]
  for repo,c in summaries.items():
   p=ROOT/'novel'/repo.replace('/','__');v=dict(repo_id=repo,**dict(c),tokenized_path=str(p/'tokenized'),parts=outputs[repo],tokenizer='Original full Mimir v1.8',overlap_receipt_sha256=file_hash(ROOT/'summary.json'),scope=result['scope'],shared_immutable_token_backing=True,sampled=False,repeat=1);write_json(p/'prepared.json',v);sources.append(v)
  write_json(ROOT/'novel-summary.json',dict(sources=sources,rows=sum(r.get('rows',0) for r in sources),tokens=sum(r.get('tokens',0) for r in sources),sampled=False,repeat=1,scope=result['scope']));write_json(ROOT/'materialization-status.json',dict(phase='complete',sources=len(sources),rows=sum(r.get('rows',0) for r in sources),tokens=sum(r.get('tokens',0) for r in sources)))
if __name__=='__main__':main()

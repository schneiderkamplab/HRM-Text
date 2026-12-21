"""Resolve translated prompt IDs against SHA256 of pinned upstream English prompts."""
import hashlib,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import quote
import tempfile
from huggingface_hub import HfApi,get_token
import pyarrow.parquet as pq,requests
from dfm12.io import load,rows,write_json
from scripts.investigate_dfm16_prompt_overlap import CAP,OUT
REPO='glaiveai/reasoning-v1-20m'
REV='da6bb3d0ff8fd8ea5abacee8519762ca6aaf367e'
def main():
 target=set()
 for p in CAP.glob('files/*/receipt.json'):
  for c in load(p)['generation_chunks']:
   target.update(x['provenance']['source_id'] for x in rows(c['input']))
 entries=HfApi().list_repo_tree(REPO,repo_type='dataset',revision=REV,path_in_repo='data')
 files={e.path:e for e in entries if e.path.endswith('.parquet')}
 token=get_token()
 headers={'Authorization':'Bearer '+token} if token else {}
 def part(name):
  dest=OUT/'english-shards'/(name.split('/')[-1]+'.json')
  if dest.exists():return load(dest)
  url=f'https://huggingface.co/datasets/{REPO}/resolve/{REV}/{quote(name)}?dfm16={time.time_ns()}'
  last=None
  for attempt in range(3):
   try:
    with tempfile.TemporaryFile(dir='/var/tmp') as f:
     sha=hashlib.sha256()
     with requests.get(url,headers=headers,stream=True,timeout=(20,120)) as response:
      response.raise_for_status()
      for block in response.iter_content(2**20):
       f.write(block);sha.update(block)
     if f.tell()!=files[name].size or sha.hexdigest()!=files[name].lfs.sha256:raise IOError('Upstream blob mismatch')
     f.seek(0)
     pf=pq.ParquetFile(f);hits=[];idx=0
     for batch in pf.iter_batches(columns=['prompt'],batch_size=8192):
      for text in batch.column(0).to_pylist():
       k=hashlib.sha256(text.encode()).hexdigest()
       if k in target:hits.append(dict(id=k,row=idx,prompt=text))
       idx+=1
    result=dict(file=name,revision=REV,scanned=idx,matches=hits);write_json(dest,result);return result
   except Exception as e:
    last=e;time.sleep(2**attempt)
  return dict(error=type(last).__name__+': '+str(last).split('?')[0][:140],file=name)
 matched=set();errors=[]
 with ThreadPoolExecutor(max_workers=12) as pool:
  for i,future in enumerate(as_completed([pool.submit(part,n) for n in files]),1):
   r=future.result()
   if 'error' in r:errors.append(r)
   matched.update(v['id'] for v in r.get('matches',[]))
   write_json(OUT/'english-status.json',dict(checked=i,total=len(files),matched_source_ids=len(matched),target_source_ids=len(target),errors=errors))
if __name__=='__main__':main()

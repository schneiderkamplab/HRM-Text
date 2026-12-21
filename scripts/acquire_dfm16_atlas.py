"""Acquire pinned Atlas source files; preserve schema and split evidence before conversion."""
import os,re,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from huggingface_hub import HfApi,hf_hub_download
import pyarrow.parquet as pq
from dfm12.io import load,rows,write_json,file_hash,lock
ROOT=Path('data/dfm16/open-work-v1-20261130/atlas').resolve()
def acquire(q):
 if not q.get('source_urls'):return dict(atlas_id=q['atlas_id'],status='linked_generation_campaign' if 'generated-answers' in q['atlas_id'] else 'held_public_export_not_identified')
 url=q['source_urls'][0];m=re.fullmatch(r'https://huggingface.co/datasets/([^/]+/[^/]+)/tree/([0-9a-f]+)',url)
 if not m:return dict(atlas_id=q['atlas_id'],status='held_non_pinned_source',url=url)
 repo,revision=m.groups();out=ROOT/repo.replace('/','__');out.mkdir(parents=True,exist_ok=True)
 with lock(out/'.lock'):
  if (out/'receipt.json').exists():return load(out/'receipt.json')
  if 'dyna-instruct' in repo or 'TrustLLM-reformulation-prompts' in repo:
   result=dict(atlas_id=q['atlas_id'],repo=repo,revision=revision,status='linked_existing_campaign',campaign='dyna-refresh-v2-20261130' if 'dyna' in repo else 'open-work-v1-20261130/trustllm');write_json(out/'receipt.json',result);return result
  info=HfApi().dataset_info(repo,revision=revision,files_metadata=True);files=[]
  write_json(out/'metadata.json',dict(repo=repo,revision=info.sha,files=[dict(path=s.rfilename,size=s.size) for s in info.siblings],languages=q['languages']))
  for s in info.siblings:
   if not s.rfilename.endswith(('.parquet','.jsonl','.json','.csv','.gz','.md')):continue
   f=Path(hf_hub_download(repo,s.rfilename,revision=revision,repo_type='dataset',local_dir=out/'download'));item=dict(file=s.rfilename,path=str(f),sha256=file_hash(f),bytes=f.stat().st_size)
   if f.suffix=='.parquet':
    p=pq.ParquetFile(f);item.update(rows=p.metadata.num_rows,schema=str(p.schema_arrow));sample=next(p.iter_batches(batch_size=10),None)
    if sample is not None:write_json(out/('schema-sample-'+file_hash(f)[:16]+'.json'),sample.to_pylist())
   files.append(item);write_json(out/'progress.json',dict(status='acquiring',completed_files=len(files),last_file=s.rfilename))
  result=dict(atlas_id=q['atlas_id'],repo=repo,revision=revision,status='acquired_pending_schema_split_overlap_review',files=files,training_ready=False);write_json(out/'receipt.json',result);return result

def main():
 ROOT.mkdir(parents=True,exist_ok=True)
 with lock(ROOT/'.controller.lock'):
  queue=list(rows('data/dfm16/trustllm-audit-queue-20261130.jsonl'));done=[];errors=[]
  with ThreadPoolExecutor(max_workers=8) as pool:
   futures={pool.submit(acquire,q):q['atlas_id'] for q in queue}
   for f in as_completed(futures):
    try:done.append(f.result())
    except Exception as e:errors.append(dict(atlas_id=futures[f],error=type(e).__name__+': '+str(e)[:300]))
    write_json(ROOT/'status.json',dict(phase='acquiring',pid=os.getpid(),sources=len(queue),completed=len(done),errors=errors));print('SOURCES',len(done),'ERRORS',len(errors),flush=True)
  write_json(ROOT/'summary.json',dict(sources=done,errors=errors,training_ready=False));write_json(ROOT/'status.json',dict(phase='complete_with_holds' if errors else 'acquisition_complete',completed=len(done),errors=errors))
if __name__=='__main__':main()

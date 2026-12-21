"""Read-only Dyna inventory, pinned to current Hub commits and October 27 baseline."""
import json,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from huggingface_hub import HfApi,hf_hub_download
OUT=Path('docs/reports/dyna-source-scan-20261130')
PRIOR=Path('docs/reports/dyna-source-scan-20261027/inventory.json')
DATA_EXT=('.parquet','.jsonl','.jsonl.gz','.json','.csv','.txt','.arrow','.gz','.zip','.zst','.xz')
def main():
 OUT.mkdir(parents=True,exist_ok=True);api=HfApi(token=os.environ.get('HF_TOKEN'));prior={r['repo']:r for r in json.loads(PRIOR.read_text())};ids=set(prior);discovery={}
 for q in ('dynaword','dyna-instruct','dynainstruct','dyna_instruct'):
  found=sorted(d.id for d in api.list_datasets(search=q));discovery[q]=found;ids.update(found)
 (OUT/'discovery.json').write_text(json.dumps(discovery,indent=2)+'\n')
 def scan(repo):
  try:
   info=api.dataset_info(repo,files_metadata=True);allfiles={s.rfilename:dict(size=s.size,blob_id=s.blob_id,sha256=getattr(s.lfs,'sha256',None)) for s in info.siblings};current={k:v for k,v in allfiles.items() if k.endswith(DATA_EXT)};old=prior.get(repo,{});previous=old.get('files',{});comparable={k:v for k,v in current.items() if k.endswith(('.parquet','.jsonl','.jsonl.gz')) and not k.startswith(('annotations/','meta/'))}
   changed=[k for k in comparable.keys()&previous.keys() if (comparable[k]['sha256'] or comparable[k]['blob_id'])!=(previous[k].get('sha256') or previous[k].get('blob_id'))]
   row=dict(repo=repo,revision=info.sha,modified=str(info.last_modified),gated=info.gated,baseline_revision=old.get('revision'),files=current,all_files=allfiles,added=sorted(comparable.keys()-previous.keys()),changed=sorted(changed),removed=sorted(previous.keys()-comparable.keys()),card=info.card_data.to_dict() if info.card_data else {},card_errors={})
   folder=OUT/repo.replace('/','__');folder.mkdir(exist_ok=True)
   for name in ('README.md','CHANGELOG.md'):
    if name not in allfiles:continue
    try:
     src=Path(hf_hub_download(repo,name,repo_type='dataset',revision=info.sha,token=os.environ.get('HF_TOKEN')));(folder/name).write_bytes(src.read_bytes())
    except Exception as e:row['card_errors'][name]=type(e).__name__
   return row
  except Exception as e:return dict(repo=repo,error=type(e).__name__)
 results=[]
 with ThreadPoolExecutor(max_workers=8) as pool:
  for f in as_completed([pool.submit(scan,r) for r in sorted(ids)]):
   r=f.result();results.append(r);(OUT/'inventory.json').write_text(json.dumps(sorted(results,key=lambda x:x['repo']),indent=2)+'\n');print(r['repo'],'new',len(r.get('added',[])),'changed',len(r.get('changed',[])),r.get('error',''),flush=True)
 (OUT/'inventory-complete.json').write_text(json.dumps(dict(repositories=len(ids),completed=len(results),errors=[r for r in results if 'error' in r]),indent=2)+'\n')
if __name__=='__main__':main()

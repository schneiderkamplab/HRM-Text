"""Pinned, bounded component samples for Dyna source triage; no training admission."""
import os,json,hashlib
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor,as_completed
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem,hf_hub_download
OUT=Path('docs/reports/dyna-source-scan-20261130')
def clipped(v):
 if isinstance(v,str):return v[:20000]
 if isinstance(v,list):return [clipped(x) for x in v[:40]]
 if isinstance(v,dict):return {k:clipped(x) for k,x in v.items()}
 return v

def sample(job):
 repo,rev,component,path=job;key=hashlib.sha256((repo+'@'+rev+'/'+path).encode()).hexdigest()[:20];dest=OUT/'samples'/f'{key}.json'
 if dest.exists():return json.loads(dest.read_text())
 r=dict(repo=repo,revision=rev,component=component,file=path,selection='first rows of first/middle/last row groups; at most 10, not random population sample',excerpt_limit_chars=20000)
 try:
  fs=HfFileSystem(token=os.environ.get('HF_TOKEN'))
  with fs.open(f'datasets/{repo}@{rev}/{path}','rb',block_size=1024*1024) as f:
   pf=pq.ParquetFile(f);r.update(rows=pf.metadata.num_rows,row_groups=pf.num_row_groups,columns=pf.schema_arrow.names,schema=str(pf.schema_arrow));samples=[]
   groups=sorted(set([0,pf.num_row_groups//2,pf.num_row_groups-1])) if pf.num_row_groups else []
   for group,limit in zip(groups,[4,3,3] if len(groups)==3 else ([5,5] if len(groups)==2 else [10])):
    size=sum(pf.metadata.row_group(group).column(c).total_compressed_size for c in range(pf.metadata.num_columns))
    if size>160*1024*1024:r.setdefault('skipped_large_row_groups',[]).append(group);continue
    batch=next(pf.iter_batches(batch_size=limit,row_groups=[group]),None)
    if batch is not None:
     for i,row in enumerate(batch.to_pylist()):samples.append(dict(row_group=group,within_group=i,data=clipped(row)))
   r['samples']=samples;r['status']='sampled' if samples else 'no_sample'
 except Exception as e:r.update(status='error',error_type=type(e).__name__)
 dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps(r,ensure_ascii=False,indent=2,default=str)+'\n');return r

def main():
 inv=json.loads((OUT/'inventory.json').read_text());jobs=[]
 for r in inv:
  if 'revision' not in r:continue
  groups=defaultdict(list)
  for path in r['files']:
   if not path.endswith('.parquet') or any(x in path.lower() for x in ('metadata','attribution','decisions','/test/','/validation/','/dev/')) or Path(path).stem in ('test','validation','dev'):continue
   parts=Path(path).parts
   comp=parts[1] if len(parts)>2 and parts[0]=='data' else str(Path(path).parent)
   groups[comp].append(path)
  for comp,paths in groups.items():
   candidates=sorted(paths,key=lambda p:(p not in set(r['added']+r['changed']),p));jobs.append((r['repo'],r['revision'],comp,candidates[0]))
 (OUT/'sample-jobs.json').write_text(json.dumps(jobs,indent=2)+'\n');print('JOBS',len(jobs),flush=True);results=[]
 with ThreadPoolExecutor(max_workers=8) as pool:
  for f in as_completed([pool.submit(sample,j) for j in jobs]):
   r=f.result();results.append({k:v for k,v in r.items() if k not in ('samples','schema')});print(r['repo'],r['component'],r['status'],r.get('rows'),flush=True)
 (OUT/'sample-summary.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()

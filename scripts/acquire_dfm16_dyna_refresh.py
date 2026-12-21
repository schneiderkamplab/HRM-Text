"""Acquire only frozen selected Dyna increments; preserve inherited data."""
import argparse,json,hashlib,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from huggingface_hub import hf_hub_download
ROOT=Path('data/dfm16/dyna-refresh-v2-20261130')
def main():
 plan=json.loads((ROOT/'selection.json').read_text());items=plan['eligible'];results=[]
 def fetch(x):
  p=Path(hf_hub_download(x['repo'],x['file'],repo_type='dataset',revision=x['revision'],local_dir=ROOT/'downloads'/x['repo'].replace('/','__')))
  with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
  assert h==x['file_sha256'];assert p.stat().st_size==x['file_bytes'];return dict(repo=x['repo'],component=x['component'],file=x['file'],path=str(p.resolve()),sha256=h,bytes=p.stat().st_size)
 with ThreadPoolExecutor(max_workers=8) as pool:
  for f in as_completed([pool.submit(fetch,x) for x in items]):
   r=f.result();results.append(r);print('verified',r['repo'],r['component'],flush=True)
 (ROOT/'acquisition.json').write_text(json.dumps(dict(status='complete',files=results),indent=2)+'\n')
if __name__=='__main__':main()

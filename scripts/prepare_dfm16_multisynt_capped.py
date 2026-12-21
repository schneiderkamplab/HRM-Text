"""Frozen 500K source-row ceiling; reuse native conversion without full-corpus dispatch."""
import os
from pathlib import Path
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from dfm12.io import load,write_json,digest,lock
from scripts import prepare_dfm16_multisynt as adapter
from scripts.prepare_dfm16_dyna import publish_audit_manifest
BASE=Path('data/dfm16/open-work-v1-20261130/multisynt').resolve()
ROOT=BASE.parent/'multisynt-capped-v1-20261204'
def shares(total,keys):
 return {k:total//len(keys)+(i<total%len(keys)) for i,k in enumerate(sorted(keys))}
def plan(jobs):
 groups=defaultdict(list)
 for j in jobs:
  if j['language']!='en':groups[j['repo'].split('/')[-1],j['language']].append(j)
 quotas={('MT-Reasoning','de'):100000,('MT-Reasoning','fr'):100000,('MT-Nemotron-CC','da'):50000,('MT-Nemotron-CC','is'):50000,('MT-Reasoning-Prompts','da'):20000}
 doc=[k for k in groups if k[0] in ('MT-Nemotron-CC','MT-HPLT2c') and k not in quotas]
 prompts=[k for k in groups if k[0]=='MT-Reasoning-Prompts' and k not in quotas]
 quotas.update(shares(150000,doc));quotas.update(shares(30000,prompts))
 result=[]
 for key,cap in sorted(quotas.items()):
  # Hash-select physical shards before reading/tokenizing records; no German-prefix bias.
  chosen=sorted(groups[key],key=digest)[:4]
  for i,j in enumerate(chosen):result.append(dict(j,source_row_cap=cap//len(chosen)+(i<cap%len(chosen)),sampling_version='bounded-source-rows-v1'))
 assert sum(j['source_row_cap'] for j in result)==500000
 return result
def init():
 adapter.ROOT=ROOT
 adapter.init()
def main():
 ROOT.mkdir(exist_ok=True)
 with lock(ROOT/'.controller.lock'):
  for name in ['downloads','english-index']:
   if not (ROOT/name).exists():(ROOT/name).symlink_to(BASE/name,target_is_directory=True)
  jobs=plan(load(BASE/'file-plan.json')['jobs']);p=ROOT/'file-plan.json'
  if p.exists():assert load(p)['jobs']==jobs
  else:write_json(p,dict(jobs=jobs,source_row_cap=500000,no_replenishment=True,training_ready=False))
  done=[];errors=[]
  # Convert local files before occupying workers with remote acquisitions.
  def priority(job):
   folder=ROOT/'files'/digest(job)
   native=ROOT/'downloads'/job['repo'].replace('/','__')/job['file']
   return (not (folder/'receipt.json').exists(),not native.is_file(),job['repo']!='MultiSynt/MT-Reasoning-Prompts')
  jobs=sorted(jobs,key=priority)
  workers=min(96,len(jobs),len(os.sched_getaffinity(0)))
  with ProcessPoolExecutor(max_workers=workers,initializer=init) as pool:
   futures={pool.submit(adapter.process,j):j for j in jobs}
   for f in as_completed(futures):
    try:done.append(f.result())
    except Exception as e:errors.append(dict(job=futures[f],error=type(e).__name__+': '+str(e)[:300]))
    write_json(ROOT/'status.json',dict(phase='preparing',pid=os.getpid(),files=len(jobs),completed=len(done),errors=errors))
  for name in ['MT-Reasoning','MT-Reasoning-Prompts','MT-Nemotron-CC','MT-HPLT2c']:
   subset=[x for x in done if x['job']['repo'].endswith('/'+name)]
   for kind in ['audit','generation']:publish_audit_manifest(ROOT/name/(kind+'-inputs'),[c for x in subset for c in x[kind+'_chunks']])
   write_json(ROOT/name/'generation-inputs/tokenizer.json',load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'])
  counts=Counter()
  for x in done:counts.update(x['counts'])
  assert counts['rows']<=500000
  write_json(ROOT/'status.json',dict(phase='complete_with_holds' if errors else 'complete',pid=os.getpid(),files=len(jobs),completed=len(done),errors=errors,counts=dict(counts),training_ready=False,pending=['source-family overlap','independent fidelity review']))
if __name__=='__main__':
 try:main()
 except BaseException as e:
  write_json(ROOT/'status.json',dict(phase='failed',pid=os.getpid(),error=type(e).__name__+': '+str(e)[:500]))
  raise

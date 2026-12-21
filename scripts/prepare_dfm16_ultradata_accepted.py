"""Verify historical UltraData audits and prepare accepted native targets, without sampling."""
import argparse,json,os,time
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor,as_completed
from dfm12.io import load,write_json,file_hash,lock,atomic
SOURCE=Path('data/dfm16/expansion-v1/converted/openbmb__UltraData-SFT-2605').resolve()
OUT=Path('data/dfm16/ultradata-accepted-v1-20261130').resolve()
MODEL='google/gemma-4-26B-A4B-it'
POLICY='plain-accept-reject-v2'

def verified_rows(chunk,source=SOURCE):
 path=source/chunk['input'];folder=source/'audit'/chunk['job_id'];receipt=load(folder/'receipt.json')
 if file_hash(path)!=chunk['sha256'] or receipt['input_sha256']!=chunk['sha256']:raise ValueError('Input hash mismatch')
 if receipt['model']!=MODEL or receipt['policy']!=POLICY:raise ValueError('Unexpected audit model/policy')
 if receipt.get('policies')!=[POLICY]:raise ValueError('Mixed or unspecified audit policies')
 if file_hash(folder/'results.jsonl')!=receipt['results_sha256']:raise ValueError('Result hash mismatch')
 source_rows=[json.loads(l) for l in path.open()];results=[json.loads(l) for l in (folder/'results.jsonl').open()]
 by={r['audit_id']:r for r in source_rows};reviews={r['audit_id']:r for r in results}
 if len(by)!=len(source_rows) or len(reviews)!=len(results) or len(by)!=chunk['rows'] or set(by)!=set(reviews):raise ValueError('Audit ID/count mismatch')
 counts=Counter();accepted=[]
 for key,row in by.items():
  result=reviews[key]
  if result.get('policy')!=POLICY:raise ValueError('Unexpected result policy')
  if result['status']!='reviewed':counts[result['status']]+=1;continue
  decision=result['review']['decision']
  if decision not in ('accept','reject'):raise ValueError('Invalid reviewed verdict')
  counts[decision]+=1
  if decision=='accept':accepted.append(row)
 if dict(counts)!=receipt['counts'] or receipt['rows']!=len(by):raise ValueError('Receipt accounting mismatch')
 return accepted,counts

def group(job):
 number,chunks,pin=job;dest=OUT/'receipts'/f'{number:05}.json'
 if dest.exists():
  receipt=load(dest)
  if receipt['manifest_sha256']!=pin:raise ValueError('Changed source manifest')
  for name,h in receipt['files'].items():
   if file_hash(OUT/name)!=h:raise ValueError('Changed prepared shard')
  return receipt
 counts=Counter();targets=Counter();files={};handles={}
 with ExitStack() as stack:
  for chunk in chunks:
   accepted,decisions=verified_rows(chunk);counts.update(decisions)
   for row in accepted:
    mode='thinking' if any(m.get('reasoning_content') for m in row['messages']) else 'direct'
    if mode not in handles:
     name=f'input/{mode}/part-{number:05}.jsonl';files[mode]=name;handles[mode]=stack.enter_context(atomic(OUT/name))
    handles[mode].write(json.dumps(row,ensure_ascii=False)+'\n')
    targets[mode]+=1 if 'target_message_index' in row else sum(m['role']=='assistant' for m in row['messages'])
 receipt=dict(manifest_sha256=pin,chunks=len(chunks),decisions=dict(counts),targets=dict(targets),files={name:file_hash(OUT/name) for name in files.values()})
 write_json(dest,receipt);return receipt

def state(phase,**kwargs):write_json(OUT/'status.json',dict(phase=phase,pid=os.getpid(),time=time.time(),sampled=False,**kwargs))
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=128);args=p.parse_args();OUT.mkdir(parents=True,exist_ok=True)
 with lock(OUT/'.lock'):
  try:
   manifest=load(SOURCE/'manifest.json');pin=file_hash(SOURCE/'manifest.json');assert pin==load(SOURCE/'readiness.json')['manifest_sha256']
   meta=load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'];meta['tokenizer_path']=str(Path(meta['tokenizer_path']).resolve())
   assert file_hash(meta['tokenizer_path'])=='12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6'
   write_json(OUT/'run.json',dict(source=str(SOURCE),manifest_sha256=pin,workers=args.workers,tokenizer=meta,tokenizer_sha256=file_hash(meta['tokenizer_path']),template_sha256=file_hash(meta['chat_template_path']),script_sha256=file_hash(__file__),inherited_content_overlap='Not certified by this materialization; reconcile before sampling',sampling=False))
   jobs=[(n,manifest['chunks'][lo:lo+256],pin) for n,lo in enumerate(range(0,len(manifest['chunks']),256))];counts=Counter();targets=Counter();done=0
   state('verifying_and_materializing',groups_done=0,groups_total=len(jobs))
   with ProcessPoolExecutor(max_workers=args.workers) as pool:
    for f in as_completed([pool.submit(group,j) for j in jobs]):
     r=f.result();counts.update(r['decisions']);targets.update(r['targets']);done+=1
     state('verifying_and_materializing',groups_done=done,groups_total=len(jobs),decisions=dict(counts));print('GROUPS',done,'/',len(jobs),dict(counts),flush=True)
   assert sum(counts.values())==sum(c['rows'] for c in manifest['chunks'])
   historical=load(SOURCE/'audit/pipeline/state.json');assert historical['phase']=='complete' and dict(counts)==historical['counts']
   write_json(OUT/'conversion.json',dict(counts=dict(targets),decisions=dict(counts),repeat=1,audit_manifest_sha256=pin,sampling=False))
   state('tokenizing',workers=args.workers,decisions=dict(counts))
   from scripts.prepare_dfm16_decisions import tokenize_source
   tokenize_source(OUT,meta,args.workers)
   import numpy as np
   for path in (OUT/'tokenized').glob('*/*/resp_len.npy'):
    lengths=np.load(path,mmap_mode='r')+np.load(path.parent/'inst_len.npy',mmap_mode='r');assert np.all(lengths<=4097),'Complete target exceeds conversion contract'
   state('accepted_targets_prepared_not_sampled',prepared=load(OUT/'prepared.json'),inherited_overlap_pending=True)
  except BaseException as e:state('failed',error=type(e).__name__+': '+str(e)[:500]);raise
if __name__=='__main__':main()

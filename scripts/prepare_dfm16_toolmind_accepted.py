"""Verify historical ToolMind audits and native tool contracts and prepare accepted native targets, without sampling."""
import argparse,json,os,time
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor,as_completed
from dfm12.io import load,write_json,file_hash,lock,atomic
SOURCE=Path('data/dfm16/expansion-v1/converted/Nanbeige__ToolMind').resolve()
OUT=Path('data/dfm16/toolmind-accepted-v1-20261130').resolve()
MODEL='google/gemma-4-26B-A4B-it'
POLICY='plain-accept-reject-v2'

from scripts.prepare_dfm16_ultradata_accepted import verified_rows

def initialize_native(meta):
 global TOK,TEMPLATE
 from tokenizers import Tokenizer
 import jinja2
 TOK=Tokenizer.from_file(meta['tokenizer_path']);TEMPLATE=jinja2.Environment().from_string(Path(meta['chat_template_path']).read_text())

def validate_native(row):
 from dfm14.native_instructions import validate
 from scripts.tokenize_chat_template import examples_from_messages,tokenize_example
 if any(m['role']=='assistant' and not (m.get('content','').strip() or m.get('tool_calls')) for m in row['messages']):raise ValueError('empty_assistant_turn')
 validate(row['messages'],row.get('tools',[]),allow_terminal_tool_calls=True)
 if row.get('provenance',{}).get('repo_id')=='SWE-bench/SWE-smith-trajectories' and row.get('target_message_index')!=len(row['messages'])-1:raise ValueError('SWE target must explicitly select final assistant turn')
 thinking=any(m.get('reasoning_content') for m in row['messages']);total=0;targets=0
 for ex in examples_from_messages(row['messages'],row.get('tools'),row.get('target_message_index')):
  encoded=tokenize_example(TOK,TEMPLATE,ex,thinking)
  if encoded is None or sum(map(len,encoded))>4096:raise ValueError('Native complete-target length contract failed')
  total+=sum(map(len,encoded));targets+=1
 if not targets or total!=row['rendered_tokens']:raise ValueError('Native rendering changed from audited conversion')
 return targets

def group(job):
 number,chunks,pin=job;dest=OUT/'receipts'/f'{number:05}.json'
 if dest.exists():
  receipt=load(dest)
  if receipt['manifest_sha256']!=pin:raise ValueError('Changed source manifest')
  for name,h in receipt['files'].items():
   if file_hash(OUT/name)!=h:raise ValueError('Changed prepared shard')
  return receipt
 counts=Counter();targets=Counter();holds=Counter();files={};handles={}
 with ExitStack() as stack:
  for chunk in chunks:
   accepted,decisions=verified_rows(chunk,SOURCE);counts.update(decisions)
   for row in accepted:
    try:target_count=validate_native(row)
    except ValueError as e:
     if str(e)!='empty_assistant_turn':raise
     name=f'post-audit-holds/part-{number:05}.jsonl'
     if 'holds' not in handles:files['holds']=name;handles['holds']=stack.enter_context(atomic(OUT/name))
     handles['holds'].write(json.dumps(dict(reason=str(e),row=row),ensure_ascii=False)+'\n');holds[str(e)]+=1;continue
    mode='thinking' if any(m.get('reasoning_content') for m in row['messages']) else 'direct'
    if mode not in handles:
     name=f'input/{mode}/part-{number:05}.jsonl';files[mode]=name;handles[mode]=stack.enter_context(atomic(OUT/name))
    handles[mode].write(json.dumps(row,ensure_ascii=False)+'\n')
    targets[mode]+=target_count
 receipt=dict(manifest_sha256=pin,chunks=len(chunks),decisions=dict(counts),targets=dict(targets),post_audit_holds=dict(holds),files={name:file_hash(OUT/name) for name in files.values()})
 write_json(dest,receipt);return receipt

def state(phase,**kwargs):write_json(OUT/'status.json',dict(phase=phase,pid=os.getpid(),time=time.time(),sampled=False,**kwargs))
def main():
 global SOURCE,OUT
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=128);p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--output',type=Path,default=OUT);args=p.parse_args();SOURCE=args.source.resolve();OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=True)
 with lock(OUT/'.lock'):
  try:
   manifest=load(SOURCE/'manifest.json');pin=file_hash(SOURCE/'manifest.json');assert pin==load(SOURCE/'readiness.json')['manifest_sha256']
   meta=load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'];meta['tokenizer_path']=str(Path(meta['tokenizer_path']).resolve())
   assert file_hash(meta['tokenizer_path'])=='12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6'
   write_json(OUT/'run.json',dict(source=str(SOURCE),manifest_sha256=pin,workers=args.workers,tokenizer=meta,tokenizer_sha256=file_hash(meta['tokenizer_path']),template_sha256=file_hash(meta['chat_template_path']),script_sha256=file_hash(__file__),inherited_content_overlap='Not certified by this materialization; reconcile before sampling',sampling=False))
   jobs=[(n,manifest['chunks'][lo:lo+16],pin) for n,lo in enumerate(range(0,len(manifest['chunks']),16))];counts=Counter();targets=Counter();holds=Counter();done=0
   state('verifying_and_materializing',groups_done=0,groups_total=len(jobs))
   with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize_native,initargs=(meta,)) as pool:
    for f in as_completed([pool.submit(group,j) for j in jobs]):
     r=f.result();counts.update(r['decisions']);targets.update(r['targets']);holds.update(r.get('post_audit_holds',{}));done+=1
     state('verifying_and_materializing',groups_done=done,groups_total=len(jobs),decisions=dict(counts));print('GROUPS',done,'/',len(jobs),dict(counts),flush=True)
   assert sum(counts.values())==sum(c['rows'] for c in manifest['chunks'])
   historical=load(SOURCE/'audit/pipeline/state.json');assert historical['phase']=='complete' and dict(counts)==historical['counts']
   write_json(OUT/'conversion.json',dict(counts=dict(targets),decisions=dict(counts),post_audit_holds=dict(holds),retained_conversations=counts['accept']-sum(holds.values()),repeat=1,audit_manifest_sha256=pin,sampling=False))
   ultra=Path('data/dfm16/ultradata-accepted-v1-20261130/status.json')
   while ultra.exists():
    other=load(ultra)
    if other['phase'] not in ('verifying_and_materializing','tokenizing'):break
    try:os.kill(other['pid'],0)
    except ProcessLookupError:break
    state('waiting_for_ultradata_cpu_completion',ultradata_status=str(ultra),decisions=dict(counts));time.sleep(30)
   state('tokenizing',workers=args.workers,decisions=dict(counts))
   from scripts.prepare_dfm16_decisions import tokenize_source
   tokenize_source(OUT,meta,args.workers)
   import numpy as np
   for path in (OUT/'tokenized').glob('*/*/resp_len.npy'):
    lengths=np.load(path,mmap_mode='r')+np.load(path.parent/'inst_len.npy',mmap_mode='r');assert np.all(lengths<=4096),'Complete target exceeds conversion contract'
   state('accepted_targets_prepared_not_sampled',prepared=load(OUT/'prepared.json'),inherited_overlap_pending=True)
  except BaseException as e:state('failed',error=type(e).__name__+': '+str(e)[:500]);raise
if __name__=='__main__':main()

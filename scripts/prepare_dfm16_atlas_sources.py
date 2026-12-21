"""Conservative pinned Atlas conversation adapters, training splits only, audit-only."""
import os,time,json,re
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import pyarrow.parquet as pq
from dfm12.io import load,rows,write_json,file_hash,digest,lock
from scripts.prepare_dfm16_generation_round import Writer,renderer
from scripts.prepare_dfm16_dyna import publish_audit_manifest
ROOT=Path('data/dfm16/open-work-v1-20261130/atlas').resolve()
def records(path):
 if path.suffix=='.parquet':
  for b in pq.ParquetFile(path).iter_batches(batch_size=256):yield from b.to_pylist()
 elif path.suffix=='.json':yield from load(path)
 else:yield from rows(path)
def messages(r,repo):
 if isinstance(r.get('chosen'),list):m=r['chosen']
 elif isinstance(r.get('messages'),list):m=r['messages']
 elif isinstance(r.get('conversations'),list):m=[dict(role={'human':'user','gpt':'assistant','system':'system'}.get(x['from'],x['from']),content=x['value']) for x in r['conversations']]
 elif repo=='NbAiLab/nynorsk_dpo':m=[dict(role='user',content='Omset teksten til nynorsk:\n\n'+r['prompt']),dict(role='assistant',content=r['chosen'])]
 elif 'instruction' in r:
  prompt=r['instruction'];context=r.get('input') or r.get('context')
  if context:prompt+='\n\n'+context
  m=[dict(role='user',content=prompt),dict(role='assistant',content=r.get('output') or r.get('response'))]
 elif 'inputs' in r:m=[dict(role='user',content=r['inputs']),dict(role='assistant',content=r['targets'])]
 elif 'question' in r:
  m=([dict(role='system',content=r['system_prompt'])] if r.get('system_prompt') else [])+[dict(role='user',content=r['question']),dict(role='assistant',content=r['response'])]
 else:raise ValueError('unrecognized_conversation_schema')
 if not m or m[-1]['role']!='assistant':raise ValueError('no_final_assistant')
 if any(x.get('role') not in ('system','user','assistant') or not isinstance(x.get('content'),str) or not x['content'].strip() for x in m):raise ValueError('unsupported_role_or_empty_content')
 if any(x.get('tool_calls') for x in m) or r.get('tools'):raise ValueError('tool_schema_requires_native_adapter')
 roles=[x['role'] for x in m if x['role']!='system']
 if roles!=['user' if i%2==0 else 'assistant' for i in range(len(roles))]:raise ValueError('invalid_role_order')
 if any(x['role']=='system' for x in m[1:]):raise ValueError('noninitial_system')
 return m

def tree_records(path):
 index={r['message_id']:r for r in records(path)}
 for leaf in index.values():
  if leaf['role']!='assistant':continue
  chain=[];seen=set();cur=leaf
  while cur:
   if cur['message_id'] in seen:raise ValueError('cyclic_tree')
   seen.add(cur['message_id']);chain.append(cur);parent=cur.get('parent_id')
   if parent and parent not in index:break
   cur=index.get(parent)
  if cur and cur.get('parent_id') not in index:continue
  if any(x.get('deleted') or x.get('review_result') is False for x in chain):continue
  yield dict(id=leaf['message_id'],language=leaf['lang'],tree_id=leaf['message_tree_id'],messages=[dict(role='user' if x['role']=='prompter' else x['role'],content=x['text']) for x in reversed(chain)])

def file_in_scope(repo,name):
 # Explicit languages from the frozen Atlas aya-collection-extra queue entry.
 return repo!='CohereLabs/aya_collection_language_split' or name.split('/')[0] in ('icelandic','norwegian')

def prepare(receipt):
 info=load(receipt);out=receipt.parent/'prepared';out.mkdir(exist_ok=True)
 with lock(out/'.lock'):
  if (out/'summary.json').exists():return load(out/'summary.json')
  if not info.get('files'):return dict(source=info['repo'],status=info['status'])
  r=renderer();w=Writer(out/'audit-inputs','instruction');counts=Counter();seen=set();fileholds=[]
  with (out/'holds.jsonl').open('w') as held:
   for f in info['files']:
    name=f['file'];path=Path(f['path'])
    if not file_in_scope(info['repo'],name):
     fileholds.append(dict(file=name,reason='outside_queued_atlas_language_scope'));continue
    if any('schema' in x for x in info['files']) and not name.endswith('.parquet'):continue
    if not name.endswith(('.parquet','.jsonl','.jsonl.gz','.json')) or name.startswith('metadata/'):continue
    if re.search(r'(^|[/_-])(test|validation|dev|eval)([/_.-]|$)',name):fileholds.append(dict(file=name,reason='evaluation_split_excluded'));continue
    if not re.search(r'(^|[/_-])train([/_.-]|$)',name):fileholds.append(dict(file=name,reason='training_split_not_established'));continue
    assert file_hash(path)==f['sha256']
    iterable=tree_records(path) if info['repo']=='OpenAssistant/oasst2' else records(path)
    for i,raw in enumerate(iterable):
     counts['input']+=1
     try:
      if not isinstance(raw,dict):raise ValueError('non_object_source_record')
      m=messages(raw,info['repo']);key=digest(m)
      if key in seen:counts['exact_duplicate']+=1;continue
      seen.add(key);n=r.count(m);provenance=dict(repo_id=info['repo'],revision=info['revision'],file=name,source_sha256=f['sha256'],row=i,source_id=raw.get('id'),tree_id=raw.get('tree_id'))
      record=dict(id=digest(provenance),audit_id=digest(provenance),messages=m,language=raw.get('language') or raw.get('language_code') or 'source_declared',provenance=provenance,rendered_tokens=n,training_ready=False,audit_context=dict(scope='Complete conversation correctness, instruction following, natural language, source fidelity. Preference chosen is not certification.',source_family=info['repo'],source_language=raw.get('language') or raw.get('lang')))
      if 'rejected' in raw:record['audit_context']['preference_rejected_present']=True
      if info['repo']=='NbAiLab/nynorsk_dpo':record['audit_context']['request_adaptation']='Explicit native Bokmal-to-Nynorsk translation request added; original prompt is bare text.'
      w.add(record);counts['candidates']+=1
     except (ValueError,TypeError,KeyError) as e:counts['held:'+str(e)[:120]]+=1;held.write(json.dumps(dict(file=name,row=i,reason=str(e)[:200]))+'\n')
    write_json(out/'progress.json',dict(counts=dict(counts),file=name))
  w.finish();publish_audit_manifest(w.path,w.chunks);result=dict(source=info['repo'],counts=dict(counts),file_holds=fileholds,chunks=[dict(c,job_id='atlas-'+digest(info['repo'])[:12]+'-'+str(i),input=str(w.path/c['input'])) for i,c in enumerate(w.chunks)],training_ready=False,overlap_pending=True);write_json(out/'summary.json',result);return result

def main():
 with lock(ROOT/'.preparation.lock'):
  submitted=set();done=[];errors=[]
  with ProcessPoolExecutor(max_workers=8) as pool:
   pending={}
   while True:
    for p in ROOT.glob('*/receipt.json'):
     if str(p) not in submitted:pending[pool.submit(prepare,p)]=str(p);submitted.add(str(p))
    for future in list(pending):
     if future.done():
      try:done.append(future.result())
      except Exception as e:errors.append(dict(source=pending[future],error=type(e).__name__+': '+str(e)[:300]))
      del pending[future]
    phase=load(ROOT/'status.json').get('phase') if (ROOT/'status.json').exists() else None
    write_json(ROOT/'preparation-status.json',dict(phase='preparing',pid=os.getpid(),sources=len(submitted),completed=len(done),errors=errors))
    if not pending and phase in ('acquisition_complete','complete_with_holds'):break
    time.sleep(15)
  publish_audit_manifest(ROOT/'audit-inputs',[c for r in done for c in r.get('chunks',[])]);write_json(ROOT/'preparation-summary.json',dict(sources=done,errors=errors,training_ready=False));write_json(ROOT/'preparation-status.json',dict(phase='complete_with_holds' if errors else 'complete',sources=len(done),errors=errors))
if __name__=='__main__':main()

"""Resumable CPU staging for Dyna increments; no acceptance or sampling implied."""
import argparse,hashlib,json,re,unicodedata,os
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
import jinja2,numpy as np,pyarrow.parquet as pq
from tokenizers import Tokenizer
from dfm12.io import file_hash,write_json,load,lock
from dfm12.records import validate_messages
from scripts.tokenize_chat_template import examples_from_messages,tokenize_example
ROOT=Path('data/dfm16/dyna-refresh-v2-20261130').resolve()

def fingerprint(messages):
 # Preserve internal whitespace/format-sensitive text. Ignore packaging IDs only.
 value=[{k:unicodedata.normalize('NFC',m[k]) for k in ('role','content')} for m in messages]
 return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def split_allowed(component,identifier):
 # Fail closed on unknown identifiers for every mixed-split component.
 if component in {'farpahc-parsing','greynir-parsing','iceec-correction','icelandic-arc-challenge','massive'}:
  return bool(re.match(re.escape(component)+r'_train_',identifier))
 if component=='multi-zebra-logic':return bool(re.search(r'_train_[0-9]+$',identifier))
 raise ValueError('unknown_split_contract')

def adapt(row,source):
 if source['split_filter']=='train_id_only' and not split_allowed(source['component'],str(row.get('id',''))):raise ValueError('not_verified_original_train_split')
 messages=[dict(m) for m in row['messages']];validate_messages(messages)
 if any(set(m)-{'role','content'} for m in messages):raise ValueError('unsupported_message_fields')
 if any(re.search(r'<\|(?:turn|channel|tool_call|tool_response)>|<(?:turn|channel)\|>|<bos>|<eos>',m['content']) for m in messages):raise ValueError('embedded_native_control_token')
 if source['component']=='muri-it-wikipedia' and any(re.search(r'\{\{|\}\}|<ref\b|<pages\b',m['content']) for m in messages if m['role']=='assistant'):raise ValueError('unresolved_wikipedia_markup')
 if source['adaptation']=='gatitos_valid_alternatives_request':
  if len(messages)!=2 or '\n\n' not in messages[0]['content']:raise ValueError('unknown_gatitos_prompt_contract')
  head,text=messages[0]['content'].split('\n\n',1)
  language={'fo':'Faroese','is':'Icelandic'}[source['language']]
  if source['language']=='fo' and not head.startswith('Translate the English text into '+language):raise ValueError('unknown_gatitos_prompt_contract')
  if source['language']=='is' and head!='Þýddu enska textann yfir á íslensku. Skilaðu öllum íslensku þýðingunum sem fylgja sem JSON-fylki af strengjum, í þeirri röð sem þær eru gefnar, og engu öðru.':raise ValueError('unknown_gatitos_prompt_contract')
  alternatives=json.loads(messages[1]['content'])
  if not isinstance(alternatives,list) or not alternatives or any(not isinstance(x,str) or not x.strip() for x in alternatives):raise ValueError('invalid_translation_alternatives')
  prefix=(f'Translate the English text into {language}. Return a JSON array of valid translations and nothing else.' if source['language']=='fo' else 'Þýddu enska textann yfir á íslensku. Skilaðu gildum íslenskum þýðingum sem JSON-fylki af strengjum og engu öðru.')
  messages[0]['content']=prefix+'\n\n'+text
 return messages

def initialize(plan):
 global TOK,TEMPLATE
 os.environ['TOKENIZERS_PARALLELISM']='false';TOK=Tokenizer.from_file(plan['tokenizer']);TEMPLATE=jinja2.Environment().from_string(Path(plan['template']).read_text())

def signature(inst,resp):
 # Only a fast prefilter. SHA256 of full native tokens decides equality.
 v=np.array([len(inst),len(resp)]+[inst[min(i,len(inst)-1)] for i in range(4)]+[resp[min(i,len(resp)-1)] for i in range(4)],dtype=np.uint64)
 weights=np.array([1000003,1000033,1000037,1000039,1000081,1000099,1000117,1000121,1000133,1000151],dtype=np.uint64)
 return int(np.sum(v*weights,dtype=np.uint64))

def process(job):
 name=job['name'];out=ROOT/'processed'/name;receipt=out/'receipt.json'
 if receipt.exists():
  r=load(receipt);assert r['input_sha256']==job['sha256'];assert file_hash(out/'candidates.jsonl')==r['output_sha256'];return r
 out.mkdir(parents=True,exist_ok=True);counts=Counter()
 with (out/'candidates.jsonl').open('w') as dest,(out/'holds.jsonl').open('w') as held:
  for line in Path(job['path']).open():
   record=json.loads(line);source=job['source'];row=record['row'];ordinal=record['ordinal'];counts['input']+=1
   locator=dict(repo=source['repo'],revision=source['revision'],file=source['file'],row=ordinal,source_id=row.get('id'),component=source['component'],source_language=row.get('language'),adaptation=source['adaptation'])
   try:
    messages=adapt(row,source);targets=[];length=0;assistant_indices=[i for i,m in enumerate(messages) if m['role']=='assistant']
    for ix,ex in zip(assistant_indices,examples_from_messages(messages)):
     encoded=tokenize_example(TOK,TEMPLATE,ex,False)
     if encoded is None:raise ValueError('unrenderable_target')
     inst,resp=encoded
     if not inst or not resp:raise ValueError('empty_native_target')
     n=len(inst)+len(resp)
     if n>4097:raise ValueError('complete_target_exceeds_context')
     ids=np.array(inst+resp,dtype=np.uint32);length+=n;targets.append(dict(target_message_index=ix,inst_len=len(inst),resp_len=len(resp),signature=signature(inst,resp),sha256=hashlib.sha256(ids.tobytes()).hexdigest()))
    if len(targets)!=len(assistant_indices) or not targets:raise ValueError('target_expansion_mismatch')
    fp=fingerprint(messages);identity=hashlib.sha256(json.dumps(locator,sort_keys=True).encode()).hexdigest()
    value=dict(id=identity,audit_id=identity,language=source['language'],task='instruction',messages=messages,provenance=locator,rendered_tokens=length,conversation_sha256=fp,target_fingerprints=targets,training_ready=False,admission_authorized=False,audit_context=dict(source_component=source['component'],declared_source_languages=row.get('language'),request_adaptation=source['adaptation'],instruction_language_note='English instructions/system messages and requested translations can be legitimate; evaluate the actual requested language.'))
    dest.write(json.dumps(value,ensure_ascii=False)+'\n');counts['candidates']+=1;counts['targets']+=len(targets);counts['tokens']+=length
   except (ValueError,TypeError,KeyError) as e:
    reason=str(e) if isinstance(e,ValueError) else type(e).__name__;counts['held:'+reason]+=1;held.write(json.dumps(dict(provenance=locator,reason=reason),ensure_ascii=False)+'\n')
 r=dict(name=name,input_sha256=job['sha256'],output_sha256=file_hash(out/'candidates.jsonl'),holds_sha256=file_hash(out/'holds.jsonl'),counts=dict(counts));write_json(receipt,r);return r

def shard(plan):
 manifest=ROOT/'shards.json'
 if manifest.exists():
  r=load(manifest);assert r['selection_sha256']==file_hash(ROOT/'selection.json');return r['jobs']
 jobs=[];acq={(r['repo'],r['component']):r for r in load(ROOT/'acquisition.json')['files']}
 for source in plan['eligible']:
  a=acq[source['repo'],source['component']];assert a['sha256']==source['file_sha256'];assert file_hash(a['path'])==a['sha256'];pf=pq.ParquetFile(a['path']);assert pf.metadata.num_rows==source['source_rows'];ordinal=0
  for batch in pf.iter_batches(batch_size=4096):
   name=f'{len(jobs):05}';path=ROOT/'shards'/f'{name}.jsonl';path.parent.mkdir(exist_ok=True)
   with path.open('w') as f:
    for row in batch.to_pylist():f.write(json.dumps(dict(ordinal=ordinal,row=row),ensure_ascii=False)+'\n');ordinal+=1
   jobs.append(dict(name=name,path=str(path),sha256=file_hash(path),source=source))
  assert ordinal==source['source_rows'];print('sharded',source['component'],ordinal,flush=True)
 write_json(manifest,dict(selection_sha256=file_hash(ROOT/'selection.json'),jobs=jobs));return jobs

def merge(jobs):
 import sqlite3
 root=ROOT/'audit-inputs';root.mkdir(exist_ok=True);db=sqlite3.connect(ROOT/'candidate-dedup.sqlite');db.execute('CREATE TABLE IF NOT EXISTS seen(hash TEXT PRIMARY KEY,first_id TEXT)');db.execute('DELETE FROM seen');chunks=[];pending=[];counts=Counter();target_hashes={}
 def flush():
  if not pending:return
  name=f'chunks/{len(chunks):05}.jsonl';path=root/name;path.parent.mkdir(exist_ok=True)
  with path.open('w') as f:
   for row in pending:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  chunks.append(dict(job_id=f'dyna-v2-{len(chunks):05}',input=name,rows=len(pending),task='instruction',sha256=file_hash(path)));pending.clear()
 with (ROOT/'duplicate-conversations.jsonl').open('w') as dup:
  for job in jobs:
   folder=ROOT/'processed'/job['name'];r=load(folder/'receipt.json');assert file_hash(folder/'candidates.jsonl')==r['output_sha256'];counts.update(r['counts'])
   for line in (folder/'candidates.jsonl').open():
    row=json.loads(line);fp=row['conversation_sha256'];prior=db.execute('SELECT first_id FROM seen WHERE hash=?',(fp,)).fetchone()
    if prior:dup.write(json.dumps(dict(id=row['id'],duplicate_of=prior[0],provenance=row['provenance']))+'\n');counts['duplicate_conversations']+=1;continue
    db.execute('INSERT INTO seen VALUES(?,?)',(fp,row['id']));pending.append(row);counts['unique_conversations']+=1
    for t in row['target_fingerprints']:target_hashes[t['sha256']]=t
    if len(pending)==256:flush()
   db.commit()
 flush();db.close();write_json(ROOT/'target-fingerprints.json',list(target_hashes.values()));write_json(root/'manifest.json',dict(status='ready_for_semantic_audit_only',chunks=chunks));write_json(root/'readiness.json',dict(status='cpu_prepared_not_admitted',manifest_sha256=file_hash(root/'manifest.json'),inherited_exact_overlap='pending',semantic_audit='pending'));write_json(ROOT/'preparation-summary.json',dict(counts=dict(counts),chunks=len(chunks),unique_target_hashes=len(target_hashes),sampled=False,training_ready=False));print('PREPARATION COMPLETE',dict(counts),flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=64);args=p.parse_args();plan=load(ROOT/'selection.json')
 with lock(ROOT/'.preparation.lock'):
  jobs=shard(plan)
  with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(plan,)) as pool:
   for f in as_completed([pool.submit(process,j) for j in jobs]):
    r=f.result();print('processed',r['name'],r['counts'],flush=True)
  merge(jobs)
if __name__=='__main__':main()

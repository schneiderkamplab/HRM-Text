"""Offline schema repair/preflight and read-only reconciliation of interrupted answers."""
import json,hashlib
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
import jsonschema
from referencing import Registry
from dfm12.io import load,write_json,file_hash,lock
from scripts.dfm16_schema import preflight_schema, corrected_schema_messages
OLD=Path('data/dfm16/expansion-v1/generation/nvidia__Nemotron-RL-instruction_following-structured_outputs').resolve()
OUT=Path('data/dfm16/structured-schema-recovery-v2-20261130').resolve()

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def inspect(job):
 number,chunk=job;p=OLD/chunk['input'];assert file_hash(p)==chunk['sha256'];rows=[json.loads(x) for x in p.read_text().splitlines()];allowed={r['audit_id'] for r in rows};assert len(allowed)==len(rows)==chunk['rows']
 folder=OLD/'audit'/chunk['job_id'];journal=folder/'results.jsonl';history={};trailing=False
 if journal.exists():
  data=journal.read_bytes();lines=data.splitlines(keepends=True)
  for i,line in enumerate(lines):
   if not line.endswith(b'\n'):
    assert i==len(lines)-1;trailing=True;break
   r=json.loads(line);assert r.get('policy')=='plain-accept-reject-v2';assert r['status']!='reviewed' or r['review']['decision'] in ('accept','reject');assert r['audit_id'] in allowed and r['audit_id'] not in history;history[r['audit_id']]=r
 receipt=folder/'receipt.json'
 if receipt.exists():
  r=load(receipt);assert not trailing and r['input_sha256']==chunk['sha256'] and r['results_sha256']==file_hash(journal)
  assert r['model']=='google/gemma-4-26B-A4B-it' and r['policy']=='plain-accept-reject-v2'
  assert set(history)==allowed and r['rows']==len(rows)
  actual=Counter(v['review']['decision'] if v['status']=='reviewed' else v['status'] for v in history.values());assert dict(actual)==r['counts']
 output=[];counts=Counter()
 for row in rows:
  old=history.get(row['audit_id']);value=dict(original_id=row['audit_id'],provenance=row['provenance'],historical_journal=str(journal) if journal.exists() else None,historical_status=old.get('status') if old else None,historical_attempt=old.get('attempt') if old else None)
  try:
   schema=preflight_schema(row['schema']);changed=schema!=row['schema'];counts['schema_valid']+=1;counts['schema_repaired']+=changed
   previous_schema=row['schema'];row={**row,'schema':schema};value.update(row=row,schema_changed=changed)
   if old:
    if old['status']=='reviewed' and old['review']['decision']=='accept':
     try:
      target=json.loads(old['candidate']['messages'][-1]['content']);jsonschema.validators.validator_for(schema)(schema,registry=Registry()).validate(target)
      value['disposition']='historical_accept_schema_valid'
     except (ValueError,KeyError,IndexError,TypeError,jsonschema.ValidationError,RecursionError) as e:value.update(disposition='historical_accept_revalidation_hold',error=type(e).__name__+': '+str(e)[:300])
    elif old['status']=='reviewed' and old['review']['decision']=='reject':value['disposition']='historical_reject_preserved'
    else:value['disposition']='historical_unresolved_budget_preserved'
   elif folder.exists():value['disposition']='interrupted_unknown_attempt_budget'
   else:
    value['disposition']='never_started_ready'
    if changed:
     row['messages']=corrected_schema_messages(row['messages'],previous_schema,schema)
     row['id']=row['audit_id']=digest(dict(original_id=value['original_id'],schema=schema,version='schema-recovery-v2'))
    row['schema_recovery']=dict(original_id=value['original_id'],source_manifest_sha256=file_hash(OLD/'manifest.json'),schema_changed=changed)
  except (ValueError,TypeError,jsonschema.SchemaError) as e:value.update(disposition='schema_hold',error=type(e).__name__+': '+str(e)[:500])
  counts[value['disposition']]+=1;output.append(value)
 path=OUT/'inspection'/f'{number:05}.jsonl';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in output))
 return dict(path=str(path),sha256=file_hash(path),counts=dict(counts),journal_sha256=file_hash(journal) if journal.exists() else None,receipt_verified=receipt.exists(),trailing_incomplete_write_preserved=trailing,rows=len(rows))

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 with lock(OUT/'.lock'):
  manifest=load(OLD/'manifest.json');assert file_hash(OLD/'manifest.json')==load(OLD/'readiness.json')['manifest_sha256'];counts=Counter();parts=[]
  with ProcessPoolExecutor(max_workers=32) as pool:
   for f in as_completed([pool.submit(inspect,j) for j in enumerate(manifest['chunks'])]):
    r=f.result();parts.append(r);counts.update(r['counts']);print('PREFLIGHT',len(parts),'/',len(manifest['chunks']),flush=True)
  chunks=[];pending=[]
  def flush():
   if not pending:return
   name=f'chunks/{len(chunks):05}.jsonl';p=OUT/name;p.parent.mkdir(exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in pending));chunks.append(dict(job_id=f'schema-v2-{len(chunks):05}',input=name,sha256=file_hash(p),rows=len(pending),task='structured_answer'));pending.clear()
  for part in sorted(parts,key=lambda x:x['path']):
   for line in Path(part['path']).open():
    r=json.loads(line)
    if r['disposition']=='never_started_ready':pending.append(r['row'])
    if len(pending)==128:flush()
  flush();write_json(OUT/'manifest.json',dict(status='ready_for_generation',chunks=chunks));write_json(OUT/'tokenizer.json',load(OLD/'tokenizer.json'))
  write_json(OUT/'readiness.json',dict(status='never_attempted_rows_only_ready',manifest_sha256=file_hash(OUT/'manifest.json'),historical_retry_budgets_preserved=True))
  write_json(OUT/'summary.json',dict(counts=dict(counts),rows=sum(p['rows'] for p in parts),parts=parts,old_manifest_sha256=file_hash(OLD/'manifest.json'),ready_rows=sum(c['rows'] for c in chunks),training_ready=False,generation_started=False,software={p:file_hash(p) for p in ['scripts/dfm16_schema.py','scripts/dfm16_answer_adapter.py','scripts/prepare_dfm16_structured_recovery.py','audit_pipeline/__main__.py']}));print('SUMMARY',dict(counts),flush=True)
if __name__=='__main__':main()

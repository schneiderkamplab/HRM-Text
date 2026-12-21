"""Pinned, full-file MultiSynt preparation; one physical partition/model per language."""
import json,os,re,sqlite3,fcntl,random
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from dfm12.io import load,rows,write_json,file_hash,digest,lock
from scripts.prepare_dfm16_generation_round import Writer,allowance
from scripts.prepare_dfm16_raw_documents import init as raw_init
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from dfm14 import transforms
from scripts.tokenize_chat_template import examples_from_messages,tokenize_example
ROOT=Path('data/dfm16/open-work-v1-20261130/multisynt').resolve()
LANG=dict(dan='da',deu='de',eng='en',fra='fr',fin='fi',hun='hu',isl='is',ita='it',nld='nl',nno='nn',nob='nb',pol='pl',por='pt_pt',ron='ro',spa='es',swe='sv',ukr='uk')
def init():
 global R
 raw_init()
 from scripts.prepare_dfm16_raw_documents import R as renderer
 R=renderer

def fetch(repo,rev,f):
 directory=ROOT/'downloads'/repo.replace('/','__')
 kwargs={}
 if os.environ.get('DFM16_AUTH_REFRESH')=='1':
  kwargs.update(token=os.environ['HF_TOKEN'],force_download=not (directory/f).is_file())
 return Path(hf_hub_download(repo,f,revision=rev,repo_type='dataset',local_dir=directory,**kwargs))

def english_index(job):
 name=job['repo'].split('/')[-1];f=job['file'];parts=f.split('/')
 if name=='MT-Reasoning':eng='data/eng_Latn/'+parts[-1]
 elif name in ('MT-Nemotron-CC','MT-HPLT2c'):eng='/'.join(parts[:2]+['eng_Latn',parts[-1]])
 else:return None
 if eng==f:return None
 key=digest([job['repo'],job['revision'],eng]);dest=ROOT/'english-index'/f'{key}.sqlite';dest.parent.mkdir(exist_ok=True)
 with dest.with_suffix('.lock').open('a') as guard:
  fcntl.flock(guard,fcntl.LOCK_EX)
  if not dest.exists():
   path=fetch(job['repo'],job['revision'],eng);partial=dest.with_suffix('.partial.sqlite')
   if partial.exists():partial.unlink()
   db=sqlite3.connect(partial);db.execute('CREATE TABLE source(id TEXT PRIMARY KEY,value TEXT)')
   for b in pq.ParquetFile(path).iter_batches(batch_size=1024):
    for r in b.to_pylist():
     identity=str(r.get('id') or r.get('warc_record_id'));db.execute('INSERT OR IGNORE INTO source VALUES (?,?)',(identity,json.dumps(r,ensure_ascii=False)))
    db.commit()
   db.close();partial.replace(dest);write_json(dest.with_suffix('.json'),dict(file=eng,sha256=file_hash(path),lookup_scope='Exact ID in matching upstream physical shard; missing IDs stay explicitly unresolved'))
 return sqlite3.connect(f'file:{dest}?mode=ro',uri=True)

def native_count(r):
 n=0;thinking=any(m.get('reasoning_content') for m in r['messages'])
 for ex in examples_from_messages(r['messages']):
  encoded=tokenize_example(R.tokenizer,R.template,ex,thinking)
  if encoded is None or sum(map(len,encoded))>4096:raise ValueError('complete_target_exceeds_4096')
  n+=sum(map(len,encoded))
 return n

def sampled_ordinals(total,cap,seed):
 if cap<0:raise ValueError('Negative source cap')
 return set(random.Random(seed).sample(range(total),min(total,cap)))

def process(job):
 key=digest(job);out=ROOT/'files'/key;out.mkdir(parents=True,exist_ok=True)
 with lock(out/'.lock'):
  if (out/'receipt.json').exists():
   r=load(out/'receipt.json')
   for c in r['audit_chunks']+r['generation_chunks']:assert file_hash(c['input'])==c['sha256']
   return r
  write_json(out/'status.json',dict(phase='acquiring',job=job));f=fetch(job['repo'],job['revision'],job['file']);sourcehash=file_hash(f);lang=job['language'];name=job['repo'].split('/')[-1];english=english_index(job)
  selected_ordinals=None
  if 'source_row_cap' in job:
   selected_ordinals=sampled_ordinals(pq.ParquetFile(f).metadata.num_rows,job['source_row_cap'],int(digest(job)[:16],16))
   write_json(out/'selection.json',dict(source_sha256=sourcehash,ordinals=sorted(selected_ordinals),cap=job['source_row_cap'],no_replenishment=True))
  audit=Writer(out/'audit','instruction');gen=Writer(out/'generation','verified_answer');counts=Counter();seen=set();i=0
  with (out/'holds.jsonl').open('w') as held:
   for batch in pq.ParquetFile(f).iter_batches(batch_size=512):
    start=i;i+=len(batch)
    offsets=[j for j in range(len(batch)) if selected_ordinals is None or start+j in selected_ordinals]
    if not offsets:continue
    for offset,raw in zip(offsets,batch.take(offsets).to_pylist()):
     ordinal=start+offset
     counts['rows']+=1;identity=str(raw.get('id') or raw.get('warc_record_id') or ordinal);provenance=dict(repo_id=job['repo'],revision=job['revision'],file=job['file'],source_sha256=sourcehash,row=ordinal,source_id=identity,document_family=digest([name,identity]),model_variant=job.get('model'),partition=job.get('partition'))
     try:
      if identity in seen:raise ValueError('duplicate_id_in_file')
      seen.add(identity);reference=None
      if english:
       match=english.execute('SELECT value FROM source WHERE id=?',(identity,)).fetchone()
       if match:reference=json.loads(match[0]);counts['english_id_matched']+=1
       else:counts['english_id_unmatched']+=1
      if name=='MT-Reasoning':
       if not all(isinstance(raw.get(k),str) and raw[k].strip() for k in ['prompt','response']):raise ValueError('missing_prompt_or_answer')
       answer=dict(role='assistant',content=raw['response'])
       if raw.get('reasoning'):answer['reasoning_content']=raw['reasoning']
       r=dict(messages=[dict(role='user',content=raw['prompt']),answer],provenance=provenance,language=lang,task='reasoning')
       r['rendered_tokens']=native_count(r)
      elif name=='MT-Reasoning-Prompts':
       if not isinstance(raw.get('text'),str) or not raw['text'].strip():raise ValueError('missing_prompt')
       r=dict(messages=[dict(role='user',content=raw['text'])],provenance=provenance,language=lang,task='prompt_quality',verification=dict(kind='reference_review',note='No reference answer supplied. Audit complete answer independently for correctness, language and instructions. Original English Glaive prompt reconciliation remains pending.'))
       allowance(R,r)
      else:
       text=raw.get('text')
       if not isinstance(text,str):raise ValueError('missing_text')
       # Keep literal escapes as source data; OCR/escaped-text quality is audited, not guessed.
       selected=transforms.window(text,R.tokenizer,int(digest(identity)[:16],16),max_tokens=1400);task=transforms.TASKS[int(digest(identity)[-8:],16)%3]
       r=transforms.transform(selected,lang,task,provenance);r['rendered_tokens']=native_count(r)
      r.update(id=digest(provenance),audit_id=digest(provenance),training_ready=False)
      context=r.setdefault('audit_context',{});context.update(translation_fidelity='Unverified until English comparison; native quality alone does not certify translation',source_locator=provenance)
      if reference:
       rendered=json.dumps(reference,ensure_ascii=False)
       if len(R.tokenizer.encode(rendered,add_special_tokens=False).ids)<=2500:context['english_reference']=reference
       else:context['english_reference_status']='Exact-ID reference exists but requires dedicated long-context comparison';counts['long_english_reference']+=1
      if name=='MT-Reasoning-Prompts':gen.add(r);audit.add(dict(r,audit_context=dict(context,scope='Check prompt intelligibility and compatible constraints only; no assistant answer yet.')))
      else:audit.add(r)
      counts['candidates']+=1
     except (ValueError,TypeError,KeyError) as e:reason=str(e)[:160];counts['held:'+reason]+=1;held.write(json.dumps(dict(row=ordinal,id=identity,reason=reason))+'\n')
    write_json(out/'status.json',dict(phase='converting',counts=dict(counts)))
  if english:english.close()
  audit.finish();gen.finish();result=dict(job=job,counts=dict(counts),input_sha256=sourcehash,audit_chunks=[dict(c,job_id='ms-'+key[:16]+'-'+str(j),input=str((audit.path/c['input']).resolve())) for j,c in enumerate(audit.chunks)],generation_chunks=[dict(c,job_id='msgen-'+key[:16]+'-'+str(j),input=str((gen.path/c['input']).resolve())) for j,c in enumerate(gen.chunks)]);write_json(out/'receipt.json',result);write_json(out/'status.json',dict(phase='complete',counts=dict(counts)));return result

def main():
 ROOT.mkdir(parents=True,exist_ok=True)
 with lock(ROOT/'.controller.lock'):
  jobs=[];variants=[]
  for q in rows('data/dfm16/multisynt-audit-queue-20261130.jsonl'):
   name=q['repo_id'].split('/')[-1];info=load('data/dfm16/multisynt-review-20261130/'+name+'.json');files=[s['rfilename'] for s in info['siblings'] if s['rfilename'].startswith('data/') and s['rfilename'].endswith('.parquet')]
   preferred={f.split('/')[3] for f in files if '/tower72b/' in f}
   for f in files:
    if '/tower9b/' in f and f.split('/')[3] in preferred:variants.append(dict(repo=q['repo_id'],file=f,reason='prefer_available_tower72b_variant'));continue
    code=next(x[:3] for x in f.split('/') if '_' in x and x[:3] in LANG);jobs.append(dict(repo=q['repo_id'],revision=q['revision'],file=f,language=LANG[code],model=next((x for x in f.split('/') if x.startswith('tower')),None),partition=f.split('/')[1]))
  write_json(ROOT/'file-plan.json',dict(jobs=jobs,alternate_variants=variants,policy='All selected physical files, no sample cap; no duplicate all/parallel/additional config aliases'))
  done=[];errors=[];counts=Counter()
  with ProcessPoolExecutor(max_workers=8,initializer=init) as pool:
   futures={pool.submit(process,j):j for j in jobs}
   for future in as_completed(futures):
    try:r=future.result();done.append(r);counts.update(r['counts'])
    except Exception as e:errors.append(dict(job=futures[future],error=type(e).__name__+': '+str(e)[:300]))
    write_json(ROOT/'status.json',dict(phase='preparing',pid=os.getpid(),files=len(jobs),completed=len(done),errors=errors,counts=dict(counts)));print('FILES',len(done),'ERRORS',len(errors),flush=True)
  for name in ['MT-Reasoning','MT-Reasoning-Prompts','MT-Nemotron-CC','MT-HPLT2c']:
   subset=[r for r in done if r['job']['repo'].endswith('/'+name)];p=ROOT/name
   publish_audit_manifest(p/'audit-inputs',[c for r in subset for c in r['audit_chunks']]);publish_audit_manifest(p/'generation-inputs',[c for r in subset for c in r['generation_chunks']]);write_json(p/'generation-inputs/tokenizer.json',load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'])
  write_json(ROOT/'status.json',dict(phase='complete_with_holds' if errors else 'complete',pid=os.getpid(),files=len(jobs),completed=len(done),errors=errors,counts=dict(counts),training_ready=False))
if __name__=='__main__':main()

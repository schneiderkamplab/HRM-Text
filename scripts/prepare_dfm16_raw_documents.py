"""Full pinned Dyna raw-file conversion; bounded CPU workers and resumable file receipts."""
import argparse,json,os,re,time
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from dfm12.io import load,rows,write_json,file_hash,digest,lock
from dfm12.prepare import Renderer
from dfm14 import transforms
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest
ROOT=Path('data/dfm16/open-work-v1-20261130/dyna-raw').resolve()
LANG={'danish':'da','english':'en','faroese':'fo','icelandic':'is','swedish':'sv','german':'de','norwegian':'nb','dutch':'nl','polish':'pl'}
def init():
 global R
 R=Renderer(load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'],max_length=4097)
 transforms.PROMPTS['en']=('Restore the corrupted text.','Continue the text; return only the missing continuation.','Fill <GAP>; return only the missing text.','Put the paragraphs in their original order; return the complete text without numbering.')
 transforms.PROMPTS['da']=('Ret den beskadigede tekst.','Fortsæt teksten; skriv kun den manglende fortsættelse.','Udfyld <GAP>; skriv kun den manglende tekst.','Sæt afsnittene i deres oprindelige rækkefølge; skriv hele teksten uden nummerering.')
def process(job):
 num,s=job;out=ROOT/'files'/f'{num:05}';out.mkdir(parents=True,exist_ok=True);receipt=out/'receipt.json'
 with lock(out/'.lock'):
  if receipt.exists():
   old=load(receipt)
   if old['source']!=s:raise ValueError('Changed source work item')
   for c in old['chunks']:
    if file_hash(c['input'])!=c['sha256']:raise ValueError('Changed completed file')
   return old
  lang=next(v for k,v in LANG.items() if k in s['repo'].split('/')[-1]);write_json(out/'status.json',dict(phase='downloading',source=s))
  f=Path(hf_hub_download(s['repo'],s['file'],revision=s['revision'],repo_type='dataset',local_dir=ROOT/'downloads'/s['repo'].replace('/','__')))
  h=file_hash(f)
  if s.get('source_sha256') and h!=s['source_sha256']:raise ValueError('Source hash mismatch')
  w=Writer(out/'audit-inputs','native_document_transform');counts=Counter();seen=set();ordinal=0
  with (out/'holds.jsonl').open('w') as held:
   for batch in pq.ParquetFile(f).iter_batches(batch_size=256):
    for row in batch.to_pylist():
     ix=ordinal;ordinal+=1;counts['documents']+=1;provenance=dict(repo_id=s['repo'],revision=s['revision'],file=s['file'],source_sha256=h,row=ix,document_id=row.get('id'),component=s['component'],license=row.get('license'),declared_split=row.get('split'),source=row.get('source'))
     try:
      if row.get('split') and str(row['split']).lower() not in ('train','training'):raise ValueError('non_training_split')
      if re.search(r'(?:^|[_/-])(test|dev|validation|eval)(?:[_/-]|$)',str(row.get('id','')),re.I):raise ValueError('heldout_id_marker')
      text=row.get('text')
      if not isinstance(text,str) or not text.strip():raise ValueError('missing_text')
      fp=digest(text)
      if fp in seen:raise ValueError('within_file_exact_document_duplicate')
      seen.add(fp);provenance['document_family']=digest([s['repo'],s['component'],row.get('id') or fp]);provenance['document_text_sha256']=fp
      selected=transforms.window(text,R.tokenizer,int(fp[:16],16),max_tokens=1400)
      task=transforms.TASKS[int(fp[-8:],16)%4]
      try:r=transforms.transform(selected,lang,task,provenance)
      except ValueError as e:
       if task!='paragraph-reordering' or str(e)!='no_three_distinct_source_paragraphs':raise
       r=transforms.transform(selected,lang,'span-filling',dict(provenance,task_fallback='paragraph-reordering lacked three distinct paragraphs'))
      n=R.count(r['messages'])
      if n>4096:raise ValueError('complete_target_exceeds_4096')
      r.update(audit_id=digest([s['repo'],s['revision'],s['file'],ix,r['id']]),rendered_tokens=n)
      r['id']=r['audit_id'];r['audit_context']['source_quality_and_split_note']='Check native language, coherent meaning and OCR. Declared train/heldout IDs were checked; document provenance and benchmark overlap remain required before admission.';w.add(r);counts['candidates']+=1;counts[r['task']]+=1
     except (ValueError,TypeError,KeyError) as e:reason=str(e)[:180];counts['held:'+reason]+=1;held.write(json.dumps(dict(row=ix,id=row.get('id'),reason=reason),ensure_ascii=False)+'\n')
    write_json(out/'status.json',dict(phase='converting',counts=dict(counts)))
  w.finish();chunks=[dict(c,job_id=f'dyna-raw-{num:05}-{j:06}',input=str((w.path/c['input']).resolve())) for j,c in enumerate(w.chunks)]
  result=dict(source=s,input_sha256=h,counts=dict(counts),chunks=chunks,holds_sha256=file_hash(out/'holds.jsonl'));write_json(receipt,result);write_json(out/'status.json',dict(phase='complete',counts=dict(counts)));return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=16);a=p.parse_args();ROOT.mkdir(parents=True,exist_ok=True)
 with lock(ROOT/'.controller.lock'):
  work=list(rows('data/dfm16/generation-preparations-v1-20261130/dyna-raw-work-packages.jsonl'));done=[];errors=[];counts=Counter()
  with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool:
   jobs={pool.submit(process,j):j[0] for j in enumerate(work)}
   for future in as_completed(jobs):
    try:r=future.result();done.append(r);counts.update(r['counts'])
    except Exception as e:errors.append(dict(job=jobs[future],error=type(e).__name__+': '+str(e)[:300]))
    write_json(ROOT/'status.json',dict(phase='preparing',pid=os.getpid(),total_files=len(work),completed=len(done),errors=errors,counts=dict(counts)));print(len(done),len(errors),dict(counts),flush=True)
  chunks=[c for r in done for c in r['chunks']];publish_audit_manifest(ROOT/'audit-inputs',chunks)
  write_json(ROOT/'status.json',dict(phase='complete_with_holds' if errors else 'complete',pid=os.getpid(),total_files=len(work),completed=len(done),errors=errors,counts=dict(counts),training_ready=False));write_json(ROOT/'preparation.json',dict(files=len(done),failed_files=errors,counts=dict(counts),native_originals_unchanged=True,remaining=['cross-file/inherited/evaluation overlap','semantic audit'],software_sha256=file_hash(__file__)))
if __name__=='__main__':main()

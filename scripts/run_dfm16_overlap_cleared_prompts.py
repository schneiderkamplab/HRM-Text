"""Generate accepted MultiSynt rows in receipt-backed waves as English locators arrive."""
import hashlib,os,signal,subprocess,time
from pathlib import Path
from dfm12.io import load,rows,file_hash,write_json,lock
from scripts.investigate_dfm16_prompt_overlap import BASE,CAP,OUT
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from scripts.run_dfm16_parallel_generation import command
from scripts.prepare_dfm16_ultradata_accepted import verified_rows
from scripts.reconcile_dfm16_glaive_ids import REV
ROOT=(BASE/'gated-gpu-work-v1-20261204/multisynt-prompts').resolve()

def run():
 scan=load(OUT/'scan-status.json')
 assert scan['checked']==scan['total'] and not scan['errors']
 excluded={i for record in rows(OUT/'pool-findings.jsonl') for hit in record.get('hits',[]) for i in hit['ids']}
 assert len(excluded)==scan['matched_prompt_ids']
 benches=load(OUT/'benchmark-source-id-check.json')
 assert len(benches)==8 and all('error' not in b for b in benches)
 benchmark_ids={i for b in benches for i in b['exact_english_matches']}
 assert not load(OUT/'eval-cache-check.json')['matches']
 assert not load(OUT/'repeated-text.json')
 proxy=ROOT/'primary-proof';proxy.mkdir(parents=True,exist_ok=True)
 if not (proxy/'audit').exists():(proxy/'audit').symlink_to((BASE/'prepared-audits/capped-MT-Reasoning-Prompts/results').resolve(),target_is_directory=True)
 accepted={}
 for receipt in CAP.glob('files/*/receipt.json'):
  rec=load(receipt)
  if not rec['generation_chunks']:continue
  for c in rec['audit_chunks']:
   verified,_=verified_rows(c,proxy)
   accepted.update({r['audit_id']:r for r in verified})
 assert len(accepted)==load(OUT/'within-selection.json')['accepted']
 used=set();combined=[]
 for wave in range(1000):
  loc={}
  for p in sorted((OUT/'english-shards').glob('*.json')):
   shard=load(p);assert shard['revision']==REV
   for m in shard['matches']:
    assert hashlib.sha256(m['prompt'].encode()).hexdigest()==m['id']
    loc.setdefault(m['id'],dict(file=shard['file'],row=m['row'],prompt=m['prompt'],revision=REV))
  dest=ROOT/'waves'/f'{wave:04}';src=dest/'inputs'
  if not (src/'readiness.json').exists():
   ids=sorted(k for k,r in accepted.items() if k not in excluded and k not in used and r['provenance']['source_id'] in loc and r['provenance']['source_id'] not in benchmark_ids)
   if not ids:break
   writer=Writer(src,'verified_answer')
   for k in ids:
    row=dict(accepted[k]);reference=loc[row['provenance']['source_id']]
    row['verification']=dict(kind='reference_review',english_source=reference,note='Check the answer to the native prompt. English is the corresponding original question, not an answer key.')
    writer.add(row)
   writer.finish()
   for c in writer.chunks:c['job_id']=f'wave-{wave:04}-'+c['job_id']
   publish_audit_manifest(src,writer.chunks)
   write_json(src/'tokenizer.json',load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'])
  chunks=load(src/'manifest.json')['chunks']
  state=dest/'results/pipeline/state.json'
  if not state.exists() or load(state)['phase']!='complete':
   write_json(ROOT/'overlap-dispatch.json',dict(phase='generating',wave=wave,rows=sum(c['rows'] for c in chunks),excluded_overlap=len(excluded)))
   subprocess.run(['flock',str(BASE/'multisynt-gemma.lock'),*command('answers',src,dest/'results')],check=True)
  for c in chunks:
   f=src/c['input'];combined.append(dict(c,input=str(f)))
   for row in rows(f):
    assert row['audit_id'] not in used
    used.add(row['audit_id'])
   output=ROOT/'results'/c['job_id'];output.parent.mkdir(exist_ok=True)
   if not output.exists():output.symlink_to(dest/'results'/c['job_id'],target_is_directory=True)
  if not (OUT/'english-status.json').exists():break
 write_json(ROOT/'overlap-dispatch.json',dict(phase='awaiting_remaining_references',generated=len(used),accepted=len(accepted),excluded_overlap=len(excluded)))
 status=load(OUT/'english-status.json')
 if status['checked']!=status['total'] or status['errors'] or len(loc)!=status['matched_source_ids']:return False
 selected=ROOT/'selected-generation';publish_audit_manifest(selected,combined)
 write_json(ROOT/'completion.json',dict(generated=len(used),excluded_overlap=sorted(excluded),held_missing_reference=sorted(set(accepted)-used-excluded),training_ready=False))
 return True

if __name__=='__main__':
 with lock(ROOT/'.overlap-controller.lock'):
  while not run():time.sleep(60)
  manifest=CAP/'MT-Reasoning-Prompts/generation-inputs/manifest.json'
  while not manifest.exists():time.sleep(15)
  write_json(CAP/'overlap-clearance.json',dict(status='complete',eligible=True,manifest_sha256=file_hash(manifest),scope='Only row-filtered selected-generation manifest',selection_sha256=file_hash(ROOT/'selected-generation/manifest.json')))

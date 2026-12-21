"""Receipt-linked second-model audits; existing audit_pipeline owns inference."""
import os,sys,time,subprocess
import os
REPLICAS = int(os.environ.get('DFM_REPLICA_COUNT', '4'))
os.environ['DFM_REPLICA_COUNT'] = str(REPLICAS)
PORTS = list(range(8800, 8800 + REPLICAS))
from pathlib import Path
import requests
from dfm12.io import load,rows,write_json,file_hash,lock
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from scripts.watch_dfm16_open_work_servers import owners
from dfm12.european_campaign import available
from scripts.serve_dfm16_independent_judge import MODEL
BASE=Path('data/dfm16/open-work-v1-20261130').resolve()
PREP=Path('data/dfm16/generation-preparations-v1-20261130').resolve()
ROOT=BASE/'independent-audits-v1-20261204'
def campaigns():
 stage=BASE/'gated-gpu-work-v1-20261204/multisynt-prompts'
 if (stage/'selected-generation/manifest.json').exists():yield 'multisynt-prompts',stage/'selected-generation',stage/'results',True
 yield 'dolci',PREP/'dolci/execution-v1/inputs',PREP/'dolci/execution-v1/results',True
 yield 'parallel',PREP/'parallel-execution-v1/selected-generation',PREP/'parallel-execution-v1/results',True
 yield 'trustllm',BASE/'trustllm/selected-generation',BASE/'trustllm/results',True
 for name in ['synlogic','cipher-rerun-v2','calendar','structured','arc-training']:
  yield name,BASE/name/'inputs',BASE/name/'results',True
 literal=BASE/'cipher-literal-recovery'
 if (literal/'inputs/manifest.json').exists():
  yield 'cipher-literal-recovery',literal/'inputs',literal/'results',True
 for name in ['structured-recovery-v2','calendar-recovery-v2']:
  if (BASE/name/'inputs/manifest.json').exists():yield name,BASE/name/'inputs',BASE/name/'results',True
 for name in ['MT-Reasoning','MT-Nemotron-CC','MT-HPLT2c']:
  stage=BASE/'prepared-audits'/('capped-'+name)
  yield name,stage/'inputs',stage/'results',False

def prepare(destination=None, entries=None):
 destination=destination or ROOT
 w=Writer(destination/'inputs','independent_complete_example_review');holds=[];pins=[];counts={}
 for name,src,out,generated in (campaigns() if entries is None else entries):
  if not (src/'manifest.json').exists():holds.append(dict(campaign=name,reason='missing_input_manifest'));continue
  duplicate_ids=set()
  if name=='cipher-literal-recovery':
   other=BASE/'cipher-rerun-v2/results'
   assert load(other/'pipeline/state.json')['phase']=='complete'
   duplicate_ids={r['audit_id'] for f in other.glob('*/results.jsonl') for r in rows(f) if r.get('review',{}).get('decision')=='accept'}
  counts[name]=0
  for c in load(src/'manifest.json')['chunks']:
   folder=out/c['job_id'];receipt=folder/'receipt.json'
   if not receipt.exists():holds.append(dict(campaign=name,chunk=c['job_id'],reason='incomplete_primary_chunk'));continue
   rec=load(receipt);f=folder/'results.jsonl'
   assert rec['input_sha256']==c['sha256'] and rec['model']=='google/gemma-4-26B-A4B-it'
   assert file_hash(f)==rec['results_sha256']
   assert file_hash(src/c['input'])==c['sha256']
   source={r['audit_id']:r for r in rows(src/c['input'])};seen=set()
   for result in rows(f):
    identity=result['audit_id'];assert identity in source and identity not in seen;seen.add(identity)
    if result.get('review',{}).get('decision')!='accept':continue
    if identity in duplicate_ids:continue
    raw=source[identity]
    if generated:
     candidate=raw if name=='cipher-literal-recovery' else result.get('candidate')
     if not candidate:raise ValueError('Accepted generation lacks candidate')
     row=dict(candidate,language=raw['language'],task='Independently check the complete answer for correctness, natural language, every instruction, and source fidelity. For translations compare the native source with the English answer; reject omissions, additions and mistranslations.',audit_context=dict(original_context=raw.get('audit_context'),verification=raw.get('verification'),primary_generator=rec['model'],source_campaign=name))
    else:
     if not raw.get('audit_context',{}).get('english_reference'):
      holds.append(dict(campaign=name,id=identity,reason='missing_or_long_english_fidelity_reference'));continue
     row=dict(raw,task='Independently compare translated content with the supplied original English reference, including reasoning and factual claims, then check the complete training task. Native fluency alone is insufficient.')
    row.update(id=name+':'+identity,audit_id=name+':'+identity,training_ready=False)
    w.add(row);counts[name]+=1
   assert len(seen)==c['rows']==rec['rows']
   pins.append(dict(path=str(receipt),sha256=file_hash(receipt)))
 n=w.finish();publish_audit_manifest(w.path,w.chunks)
 write_json(destination/'preparation.json',dict(rows=n,counts=counts,holds=holds,primary_receipts=pins,judge=MODEL,independent_model=True,training_ready=False,remaining=['provenance/overlap','parallel alignment','accepted-only materialization']))
 return n

def stage_campaign(entry):
 name,src,out,generated=entry
 destination=ROOT/'staged'/name
 destination.mkdir(parents=True,exist_ok=True)
 with lock(destination/'.prepare.lock'):
  if not (destination/'preparation.json').exists():
   prepare(destination,[entry])
 return destination

def assemble():
 chunks=[];pins=[];counts={};holds=[]
 for entry in campaigns():
  destination=stage_campaign(entry)
  receipt=load(destination/'preparation.json')
  for pin in receipt['primary_receipts']:
   if file_hash(pin['path'])!=pin['sha256']:raise ValueError('Primary receipt changed')
  for c in load(destination/'inputs/manifest.json')['chunks']:
   chunks.append(dict(c,job_id=entry[0]+'-'+c['job_id'],input=str(destination/'inputs'/c['input'])))
  pins.extend(receipt['primary_receipts']);counts.update(receipt['counts']);holds.extend(receipt['holds'])
 publish_audit_manifest(ROOT/'inputs',chunks)
 write_json(ROOT/'preparation.json',dict(rows=sum(counts.values()),counts=counts,holds=holds,primary_receipts=pins,judge=MODEL,training_ready=False))

def main(staged_only=False):
 ROOT.mkdir(exist_ok=True)
 with lock(ROOT/'.lock'):
  def status(phase,**kw):write_json(ROOT/'status.json',dict(phase=phase,pid=os.getpid(),**kw))
  final=BASE/'prepared-audits/launch-state.json'
  while not staged_only and (not final.exists() or load(final).get('phase') not in ('complete_without_sampling','failed','stopped')):
   status('queued_after_primary_campaigns',dependency=str(final));time.sleep(30)
  if not (ROOT/'preparation.json').exists():status('preparing_receipt_linked_inputs');assemble()
  else:
   for p in load(ROOT/'preparation.json')['primary_receipts']:assert file_hash(p['path'])==p['sha256']
  stable=0
  while stable<1:
   if (BASE/'independent-audits-v1-20261204/gemma-only.request').exists():
    status('held_by_user_gemma_only');stable=0;time.sleep(15);continue
   free,_=available(REPLICAS);busy=owners();stable=stable+1 if free and not busy else 0
   status('waiting_for_owned_primary_servers_to_stop',stable_checks=stable,owner_pids=busy)
   if not stable:time.sleep(15)
  from scripts import dfm16_judge_comparison as cmp
  frozen=load(cmp.ROOT/'freeze.json')
  assert frozen['manifest']==file_hash(cmp.ROOT/'inputs/manifest.json') and frozen['labels']==file_hash(cmp.ROOT/'labels.json')
  metrics={}
  for model in (cmp.BASELINE,cmp.CHALLENGER):
   trial=cmp.ROOT/model.split('/')[-1];trial.mkdir(exist_ok=True)
   if not (trial/'inputs').exists():(trial/'inputs').symlink_to(cmp.ROOT/'inputs',target_is_directory=True)
   def trial_status(phase,**kw):
    status('comparing_judges',trial=model,trial_phase=phase,**kw)
   timing=trial/'timing.json'
   if not timing.exists():
    elapsed=serve_audit(trial,model,trial_status)
    write_json(timing,dict(seconds=elapsed))
   metrics[model]=cmp.score(trial/'results',model)
   metrics[model]['examples_per_second']=2*frozen['pairs']/load(timing)['seconds']
  chosen=cmp.winner(metrics[cmp.BASELINE],metrics[cmp.CHALLENGER])
  write_json(cmp.ROOT/'selection.json',dict(selected=chosen,metrics=metrics,freeze=frozen))
  serve_audit(ROOT,chosen,status)

def serve_audit(ROOT,MODEL,status):
  server=ROOT/f'servers-{time.time_ns()}'
  with (ROOT/'server.log').open('a') as log:proc=subprocess.Popen([sys.executable,'scripts/serve_dfm16_independent_judge.py','--root',str(server)],env={**os.environ,'DFM16_JUDGE_MODEL':MODEL,'DFM_REPLICA_COUNT':str(REPLICAS)},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   start=time.monotonic()
   while True:
    if proc.poll() is not None:raise RuntimeError('Independent server exited')
    flags=[]
    for port in PORTS:
     try:flags.append(any(m['id']==MODEL for m in requests.get(f'http://127.0.0.1:{port}/v1/models',timeout=2).json()['data']))
     except Exception:flags.append(False)
    if all(flags):break
    if time.monotonic()-start>7200:raise TimeoutError('Independent server startup')
    status('independent_servers_starting',ready=flags,server_root=str(server));time.sleep(15)
   status('auditing',judge=MODEL,server_root=str(server))
   audit_start=time.monotonic()
   subprocess.run([sys.executable,'-m','audit_pipeline','audit','--root',str(ROOT/'inputs'),'--output',str(ROOT/'results'),'--model',MODEL,'--ports',','.join(map(str,PORTS)),'--concurrency','128'],check=True)
   state=load(ROOT/'results/pipeline/state.json');assert state['phase']=='complete'
   elapsed=time.monotonic()-audit_start
   status('results_complete_cleaning_owned_servers',counts=state['counts'],judge=MODEL)
  finally:
   server.mkdir(exist_ok=True);(server/'stop.request').touch()
   try:proc.wait(timeout=300)
   except subprocess.TimeoutExpired:status('owned_server_cleanup_pending',server_root=str(server));raise
   if os.environ.get('DFM16_COORDINATED_HANDOFF'):
    cleanups = sorted(server.glob('gpu*/cleanup.json'))
    assert proc.returncode == 0 and (server/'stopped.json').exists()
    assert len(cleanups) == REPLICAS and all(not load(p)['survivors'] for p in cleanups)
    write_json(ROOT/'audit-gpus-released.json',dict(server_root=str(server),replicas=REPLICAS,
               cleanup_receipts={str(p.relative_to(server)):file_hash(p) for p in cleanups},time=time.time()))
  status('complete_not_admitted',counts=state['counts'],judge=MODEL,server_exit_code=proc.returncode)
  return elapsed
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path);parser.add_argument('--campaign-root',type=Path);args=parser.parse_args()
 if args.root:ROOT=args.root.resolve()
 if args.campaign_root:
  selected=args.campaign_root.resolve()
  def campaigns():yield 'multisynt-prompts',selected/'selected-generation',selected/'results',True
 try:main()
 except BaseException as e:
  write_json(ROOT/'status.json',dict(phase='failed',pid=os.getpid(),error=type(e).__name__+': '+str(e)[:500]))
  raise

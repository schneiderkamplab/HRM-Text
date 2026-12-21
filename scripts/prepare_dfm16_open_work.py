"""Publish existing prepared data for shared runtime; arm serial dependency handoffs."""
import json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
from dfm12.io import load,rows,write_json,file_hash
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from scripts.prepare_dfm16_generation_round import Writer
from audit_pipeline.__main__ import verify
ROOT=Path('data/dfm16/open-work-v1-20261130').resolve()
PREP=Path('data/dfm16/generation-preparations-v1-20261130').resolve()
MODEL='google/gemma-4-26B-A4B-it'

def alias(src,dst):
 src=Path(src).resolve();m=load(src/'manifest.json');chunks=[]
 if (dst/'origin.json').exists() and load(dst/'origin.json')['manifest_sha256']==file_hash(src/'manifest.json'):
  assert load(dst/'readiness.json')['manifest_sha256']==file_hash(dst/'manifest.json')
  return sum(c['rows'] for c in load(dst/'manifest.json')['chunks'])
 assert load(src/'readiness.json')['manifest_sha256']==file_hash(src/'manifest.json')
 for c in m['chunks']:
  f=src/c['input'];assert file_hash(f)==c['sha256'];assert sum(1 for _ in rows(f))==c['rows'];chunks.append(dict(c,input=str(f.resolve())))
 publish_audit_manifest(dst,chunks)
 for name in ['tokenizer.json','preparation.json']:
  if (src/name).exists():shutil.copy2(src/name,dst/name)
 write_json(dst/'origin.json',dict(root=str(src),manifest_sha256=file_hash(src/'manifest.json')))
 return sum(c['rows'] for c in chunks)

def reset_unused_config(output):
 p=output/'pipeline/configuration.json'
 if p.exists():
  if list(output.glob('*/results.jsonl')) or list(output.glob('*/receipt.json')):raise RuntimeError('Cannot migrate campaign with attempts: '+str(output))
  archive=output/'preflight-migrations';archive.mkdir(exist_ok=True);p.rename(archive/f'configuration-{time.time_ns()}.json')

def spawn(out):
 p=out/'launch-state.json'
 if p.exists():
  st=load(p);pid=st.get('pid');cmd=Path(f'/proc/{pid}/cmdline')
  if cmd.exists() and b'watch_dfm16_generation_handoff.py' in cmd.read_bytes():return pid
 log=(out/'handoff.log').open('a');proc=subprocess.Popen([sys.executable,'scripts/watch_dfm16_generation_handoff.py','--handoff',str(out/'handoff.json')],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONPATH':'.:scripts'});write_json(out/'launch.json',dict(pid=proc.pid,script_sha256=file_hash('scripts/watch_dfm16_generation_handoff.py')));return proc.pid

def arm(name,src,kind,after):
 out=ROOT/name;n=alias(src,out/'inputs');output=out/'results';verify(kind,out/'inputs',output,MODEL)
 cmd=[sys.executable,'-m','audit_pipeline',kind,'--root',str(out/'inputs'),'--output',str(output),'--model',MODEL,'--ports','8800,8801,8802,8803,8804,8805,8806,8807','--concurrency','128'];write_json(out/'handoff.json',dict(command=cmd,output=str(output),after=[str(after)],dependency_mode='terminal',rows=n,starts_gpu_servers=False));pid=spawn(out);return dict(name=name,rows=n,pid=pid,after=str(after),state=str(out/'launch-state.json'))

def main():
 ROOT.mkdir(exist_ok=True)
 # Existing Dyna watcher reads handoff at dispatch; leave original manifest unchanged.
 dyna=Path('data/dfm16/dyna-refresh-v2-20261130').resolve();alias(dyna/'novel-audit-inputs',ROOT/'dyna-runtime-inputs');h=load(dyna/'audit-handoff.json');h['command'][h['command'].index('--root')+1]=str(ROOT/'dyna-runtime-inputs');h['root']=str(ROOT/'dyna-runtime-inputs');write_json(dyna/'audit-handoff.json',h)
 # Repair no-attempt preflights after adding the isolated literal cipher comparator.
 for root,output,kind in [(PREP/'dolci/execution-v1/inputs',PREP/'dolci/execution-v1/results','answers'),(PREP/'parallel-execution-v1/source-audit',PREP/'parallel-execution-v1/source-audit/audit','audit')]:
  reset_unused_config(output);verify(kind,root,output,MODEL)
 # Freeze repaired cipher family separately; never edit pinned upstream checkout.
 croot=ROOT/'cipher-prepared';w=Writer(croot,'verified_answer');old=Path('data/dfm16/synlogic-generation-v2-20261130').resolve()
 from scripts.dfm16_cipher_verifier import reference,verify as cipher_check
 cipher_holds=[]
 for r in rows(old/'holds/cipher-verifier.jsonl'):
  answer=r['verification']['game']['answer']
  try:expected=reference(answer)
  except ValueError:
   cipher_holds.append(dict(id=r['id'],reason='malformed_source_reference',answer=answer));continue
  fixture=json.dumps([expected] if isinstance(expected,list) else [[expected]]);assert cipher_check(fixture,answer);assert not cipher_check('[["__INVALID_NO_SOLUTION__"]]',answer)
  r['verification']=dict(kind='synlogic_cipher_v2',answer=answer,original_task='cipher',original_reference=answer);r['provenance']=dict(r['provenance'],verifier_repair='literal_cipher_v2');w.add(r)
 write_json(croot/'source-reference-holds.json',cipher_holds)
 n=w.finish();publish_audit_manifest(croot,w.chunks);shutil.copy2(old/'tokenizer.json',croot/'tokenizer.json')
 result=[];after=PREP/'parallel-execution-v1/launch-state.json'
 # TrustLLM shares the source-audit -> generation runner, with a campaign-specific receipt.
 out=ROOT/'trustllm';alias(PREP/'trustllm/prompt-audit',out/'source-audit');n=alias(PREP/'trustllm/generation',out/'all-generation');verify('audit',out/'source-audit',out/'source-audit/audit',MODEL)
 write_json(out/'stage-policy.json',dict(status='reformulation_answers_complete_not_admitted',pending=['inherited and evaluation overlap','independent complete-conversation audit']))
 write_json(out/'handoff.json',dict(command=[sys.executable,'scripts/run_dfm16_parallel_generation.py','--root',str(out)],output=str(out/'results'),after=[str(after)],dependency_mode='terminal',rows=n,starts_gpu_servers=False));pid=spawn(out);result.append(dict(name='trustllm',rows=n,pid=pid,state=str(out/'launch-state.json')));after=out/'launch-state.json'
 for name,src in [('synlogic',old),('cipher',croot),('calendar',Path('data/dfm16/expansion-v1/generation/nvidia__Nemotron-RL-agent-calendar_scheduling')),('structured',Path('data/dfm16/structured-schema-recovery-v2-20261130'))]:
  r=arm(name,src,'answers',after);result.append(r);after=Path(r['state'])
 write_json(ROOT/'armed-ready-campaigns.json',result);print(json.dumps(result),flush=True)
if __name__=='__main__':main()
